-- MySQL 8.0.29+，在 01_schema.sql 之后执行。跨表校验与业务写入属于同一事务。
DELIMITER $$
CREATE PROCEDURE IF NOT EXISTS CheckDigestItem(
    IN digest_id VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci,
    IN article_id VARCHAR(32) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci,
    IN item_position INT
)
READS SQL DATA
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM `Digest` d
        JOIN `GenerationTask` t ON t.`任务编号` = d.`任务编号`
        JOIN `Article` a ON a.`任务编号` = t.`任务编号`
        WHERE d.`清单编号` = digest_id AND a.`文章编号` = article_id
          AND item_position BETWEEN 1 AND t.`清单上限`
    ) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '条目必须来自本任务且展示位置不得超过清单上限';
    END IF;
END$$

CREATE TRIGGER IF NOT EXISTS CheckDigestItemInsert
BEFORE INSERT ON `DigestItem` FOR EACH ROW
CALL CheckDigestItem(NEW.`清单编号`, NEW.`文章编号`, NEW.`展示位置`)$$

CREATE TRIGGER IF NOT EXISTS CheckDigestItemUpdate
BEFORE UPDATE ON `DigestItem` FOR EACH ROW
CALL CheckDigestItem(NEW.`清单编号`, NEW.`文章编号`, NEW.`展示位置`)$$

CREATE TRIGGER IF NOT EXISTS CheckDigestTask
BEFORE INSERT ON `Digest` FOR EACH ROW
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM `GenerationTask`
        WHERE `任务编号` = NEW.`任务编号` AND `用户编号` = NEW.`用户编号`
          AND `任务状态` = 'succeeded' AND `示例标记` = NEW.`示例标记`
    ) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = '清单必须关联本人已成功的任务且示例标记一致';
    END IF;
END$$
DELIMITER ;
