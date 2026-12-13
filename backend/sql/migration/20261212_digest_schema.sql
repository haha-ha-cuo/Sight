-- MySQL 8.0.29+，适用于包含 article_read_records 的七表版本。
-- 暂停写入。源库默认为 `sight_legacy`，如有更名，请替换本文件中的 `sight_legacy`. 前缀。
-- 另建空库并选中它，依次运行 create/01_schema.sql、create/02_integrity.sql、本文件。
-- 仅复制数据，不删除旧库。验证新库后再切换 MYSQL_DATABASE；失败时回滚本次导入。
SET NAMES utf8mb4;
SET @sight_previous_zone = @@session.time_zone;
SET time_zone = '+00:00';
DROP PROCEDURE IF EXISTS MigrateSight20261212;
DELIMITER $$
CREATE PROCEDURE MigrateSight20261212()
BEGIN
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;
    START TRANSACTION;
    IF EXISTS (SELECT 1 FROM `User`) OR EXISTS (SELECT 1 FROM information_schema.tables
        WHERE table_schema = DATABASE() AND table_name = 'users') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '请选择已初始化的空目标库';
    END IF;

    INSERT INTO `User` (`用户编号`, `用户名`, `密码哈希`, `注册时间`)
    SELECT id, username, password_hash, created_at FROM `sight_legacy`.users;
    INSERT INTO `AgentProfile` (`配置编号`, `用户编号`, `配置名称`, `模型供应商`, `模型名称`, `系统提示词`, `创建时间`)
    SELECT id, user_id, name, provider, model, system_prompt, created_at FROM `sight_legacy`.agent_profiles;
    INSERT INTO `RssSource` (`订阅编号`, `用户编号`, `订阅名称`, `订阅地址`, `创建时间`)
    SELECT id, user_id, name, url, created_at FROM `sight_legacy`.rss_sources;
    INSERT INTO `Conversation` (`会话编号`, `用户编号`, `配置编号`, `会话标题`, `配置名称快照`,
        `供应商快照`, `模型快照`, `系统提示词快照`, `并发版本`, `创建时间`, `更新时间`)
    SELECT id, user_id, agent_id, title, agent_name, provider, model, system_prompt,
        revision, created_at, updated_at FROM `sight_legacy`.conversations;
    INSERT INTO `Message` (`消息编号`, `会话编号`, `会话内序号`, `角色`, `消息内容`, `发送时间`)
    SELECT id, conversation_id, position, role, content, created_at FROM `sight_legacy`.messages;
    INSERT INTO `ReadingRecord` (`记录编号`, `用户编号`, `标题快照`, `原文地址`, `来源名称`, `最近打开时间`)
    SELECT id, user_id, title, url, source, read_at FROM `sight_legacy`.article_read_records;

    -- 旧版只有公开结果时，以清单编号标识对应任务，时间取已有生成时间，缺失配置留空。
    INSERT INTO `GenerationTask` (`任务编号`, `用户编号`, `配置编号`, `阅读需求`, `清单上限`,
        `请求模式`, `示例标记`, `配置名称快照`, `供应商快照`, `模型快照`, `系统提示词快照`,
        `任务状态`, `警告信息`, `开始时间`, `结束时间`, `创建时间`)
    SELECT COALESCE(j.task_id, r.id), r.user_id, a.`配置编号`, COALESCE(j.requirement, ''),
        COALESCE(j.max_items, 20), COALESCE(j.requested, j.actual, 'feed'), COALESCE(j.demo, 0),
        COALESCE(j.agent_name, ''), COALESCE(j.provider, ''), COALESCE(j.model, ''),
        COALESCE(j.prompt, ''), 'succeeded', COALESCE(r.payload->'$.warnings', JSON_ARRAY()),
        COALESCE(j.started, j.generated_at, r.created_at), COALESCE(j.finished, j.generated_at, r.created_at),
        COALESCE(j.started, j.generated_at, r.created_at)
    FROM `sight_legacy`.digest_records r
    JOIN JSON_TABLE(r.payload, '$' COLUMNS (
        task_id VARCHAR(32) PATH '$.generation.task.id',
        agent_id VARCHAR(32) PATH '$.generation.task.agent_snapshot.id',
        agent_name VARCHAR(60) PATH '$.generation.task.agent_snapshot.name',
        provider VARCHAR(20) PATH '$.generation.task.agent_snapshot.provider',
        model VARCHAR(100) PATH '$.generation.task.agent_snapshot.model',
        prompt TEXT PATH '$.generation.task.agent_snapshot.system_prompt',
        max_items INT PATH '$.generation.task.rules_snapshot.limit',
        requirement VARCHAR(1000) PATH '$.task.requirement',
        requested VARCHAR(8) PATH '$.task.requested_mode',
        actual VARCHAR(8) PATH '$.mode', demo BOOL PATH '$.demo',
        started DATETIME(6) PATH '$.task.started_at',
        finished DATETIME(6) PATH '$.task.finished_at',
        generated_at DATETIME(6) PATH '$.generated_at'
    )) j
    LEFT JOIN `AgentProfile` a ON a.`配置编号` = CAST(j.agent_id AS BINARY)
        AND a.`用户编号` = CAST(r.user_id AS BINARY);

    INSERT INTO `Digest` (`清单编号`, `用户编号`, `任务编号`, `清单标题`, `清单概览`, `实际模式`, `示例标记`, `生成时间`)
    SELECT r.id, r.user_id, COALESCE(r.payload->>'$.generation.task.id', r.id),
        COALESCE(r.payload->>'$.title', '资讯阅读清单'), r.overview,
        COALESCE(r.payload->>'$.mode', 'feed'), COALESCE(j.demo, 0), COALESCE(j.generated_at, r.created_at)
    FROM `sight_legacy`.digest_records r
    JOIN JSON_TABLE(r.payload, '$' COLUMNS (
        demo BOOL PATH '$.demo', generated_at DATETIME(6) PATH '$.generated_at'
    )) j;

    INSERT INTO `TaskSource` (`来源记录编号`, `任务编号`, `订阅编号`, `请求顺序`, `源名称快照`,
        `源地址快照`, `采集结果`, `采集条数`, `错误说明`)
    SELECT REPLACE(UUID(), '-', ''), d.`任务编号`, s.`订阅编号`, j.pos,
        COALESCE(j.feed_name, snap.source_name, j.url), j.url, j.outcome, j.quantity, j.error_message
    FROM `sight_legacy`.digest_records r JOIN `Digest` d ON d.`清单编号` = CAST(r.id AS BINARY)
    JOIN JSON_TABLE(r.payload, '$.sources[*]' COLUMNS (
        pos FOR ORDINALITY, feed_name TEXT PATH '$.name', url TEXT PATH '$.url',
        outcome VARCHAR(8) PATH '$.status', quantity INT PATH '$.count', error_message TEXT PATH '$.message'
    )) j
    LEFT JOIN JSON_TABLE(r.payload, '$.generation.task.sources_snapshot[*]' COLUMNS (
        pos FOR ORDINALITY, source_id VARCHAR(32) PATH '$.id', source_name TEXT PATH '$.name'
    )) snap ON snap.pos = j.pos
    LEFT JOIN `RssSource` s ON s.`订阅编号` = CAST(snap.source_id AS BINARY)
        AND s.`用户编号` = CAST(r.user_id AS BINARY);

    -- 旧文章编号是 URL 摘要，在不同清单可重复。按清单与原编号生成新键，条目使用同一映射。
    INSERT INTO `Article` (`文章编号`, `任务编号`, `订阅编号`, `标题`, `原文地址`, `来源名称`,
        `来源地址`, `发布时间`, `订阅摘要`, `采集时间`)
    SELECT LEFT(SHA2(CONCAT(r.id, ':', j.article_id), 256), 32), d.`任务编号`, s.`订阅编号`,
        j.title, j.url, j.source_name, j.source_url, j.published, COALESCE(j.feed_summary, ''),
        COALESCE(j.collected, d.`生成时间`)
    FROM `sight_legacy`.digest_records r JOIN `Digest` d ON d.`清单编号` = CAST(r.id AS BINARY)
    JOIN JSON_TABLE(COALESCE(r.payload->'$.generation.articles', r.payload->'$.articles'), '$[*]' COLUMNS (
        article_id VARCHAR(32) PATH '$.id', source_id VARCHAR(32) PATH '$.source_id',
        title TEXT PATH '$.title', url TEXT PATH '$.url', source_name TEXT PATH '$.source',
        source_url TEXT PATH '$.source_url', feed_summary TEXT PATH '$.feed_summary',
        published DATETIME(6) PATH '$.published_at', collected DATETIME(6) PATH '$.collected_at'
    )) j
    LEFT JOIN `RssSource` s ON s.`订阅编号` = CAST(j.source_id AS BINARY)
        AND s.`用户编号` = CAST(r.user_id AS BINARY);

    INSERT INTO `DigestItem` (`条目编号`, `清单编号`, `文章编号`, `标题快照`, `链接快照`, `摘要`,
        `摘要类型`, `入选理由`, `相关性评分`, `展示位置`)
    SELECT COALESCE(j.item_id, REPLACE(UUID(), '-', '')), r.id,
        LEFT(SHA2(CONCAT(r.id, ':', j.article_id), 256), 32), j.title, j.url, j.summary,
        COALESCE(j.kind, 'feed'), COALESCE(j.reason, ''), j.score, j.pos
    FROM `sight_legacy`.digest_records r
    JOIN JSON_TABLE(r.payload, '$.articles[*]' COLUMNS (
        pos FOR ORDINALITY, item_id VARCHAR(32) PATH '$.item_id', article_id VARCHAR(32) PATH '$.id',
        title TEXT PATH '$.title', url TEXT PATH '$.url', summary TEXT PATH '$.summary',
        kind VARCHAR(8) PATH '$.summary_kind', reason TEXT PATH '$.reason', score DOUBLE PATH '$.score'
    )) j;
    COMMIT;
END$$
DELIMITER ;
CALL MigrateSight20261212();
DROP PROCEDURE MigrateSight20261212;
SET time_zone = @sight_previous_zone;
