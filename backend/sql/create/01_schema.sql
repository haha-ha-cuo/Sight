-- MySQL 8.0.29+，先选择目标库。建表后执行 02_integrity.sql。
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS `User` (
    `用户编号` VARCHAR(32) PRIMARY KEY,
    `用户名` VARCHAR(32) NOT NULL UNIQUE,
    `密码哈希` VARCHAR(255) NOT NULL,
    `注册时间` DATETIME(6) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `AgentProfile` (
    `配置编号` VARCHAR(32) PRIMARY KEY,
    `用户编号` VARCHAR(32) NOT NULL,
    `配置名称` VARCHAR(60) NOT NULL,
    `模型供应商` VARCHAR(20) NOT NULL,
    `模型名称` VARCHAR(100) NOT NULL,
    `系统提示词` TEXT NOT NULL,
    `创建时间` DATETIME(6) NOT NULL,
    INDEX `ix_AgentProfile_用户编号` (`用户编号`),
    FOREIGN KEY (`用户编号`) REFERENCES `User` (`用户编号`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `RssSource` (
    `订阅编号` VARCHAR(32) PRIMARY KEY,
    `用户编号` VARCHAR(32) NOT NULL,
    `订阅名称` VARCHAR(80) NOT NULL,
    `订阅地址` VARCHAR(2048) COLLATE utf8mb4_bin NOT NULL,
    `创建时间` DATETIME(6) NOT NULL,
    UNIQUE KEY uq_source_url (`用户编号`, (UNHEX(SHA2(`订阅地址`, 256)))),
    FOREIGN KEY (`用户编号`) REFERENCES `User` (`用户编号`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `Conversation` (
    `会话编号` VARCHAR(32) PRIMARY KEY,
    `用户编号` VARCHAR(32) NOT NULL,
    `配置编号` VARCHAR(32),
    `会话标题` VARCHAR(80) NOT NULL,
    `配置名称快照` VARCHAR(60) NOT NULL,
    `供应商快照` VARCHAR(20) NOT NULL,
    `模型快照` VARCHAR(100) NOT NULL,
    `系统提示词快照` TEXT NOT NULL,
    `并发版本` INT NOT NULL,
    `创建时间` DATETIME(6) NOT NULL,
    `更新时间` DATETIME(6) NOT NULL,
    INDEX ix_conversation_recent (`用户编号`, `更新时间`),
    FOREIGN KEY (`用户编号`) REFERENCES `User` (`用户编号`),
    FOREIGN KEY (`配置编号`) REFERENCES `AgentProfile` (`配置编号`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `Message` (
    `消息编号` VARCHAR(32) PRIMARY KEY,
    `会话编号` VARCHAR(32) NOT NULL,
    `会话内序号` INT NOT NULL CHECK (`会话内序号` > 0),
    `角色` VARCHAR(12) NOT NULL CHECK (`角色` IN ('user', 'assistant')),
    `消息内容` TEXT NOT NULL,
    `发送时间` DATETIME(6) NOT NULL,
    UNIQUE (`会话编号`, `会话内序号`),
    FOREIGN KEY (`会话编号`) REFERENCES `Conversation` (`会话编号`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `GenerationTask` (
    `任务编号` VARCHAR(32) PRIMARY KEY,
    `用户编号` VARCHAR(32) NOT NULL,
    `配置编号` VARCHAR(32),
    `阅读需求` VARCHAR(1000) NOT NULL,
    `清单上限` INT NOT NULL CHECK (`清单上限` BETWEEN 1 AND 20),
    `请求模式` VARCHAR(8) NOT NULL CHECK (`请求模式` IN ('feed', 'ai')),
    `示例标记` BOOL NOT NULL,
    `配置名称快照` VARCHAR(60) NOT NULL,
    `供应商快照` VARCHAR(20) NOT NULL,
    `模型快照` VARCHAR(100) NOT NULL,
    `系统提示词快照` TEXT NOT NULL,
    `任务状态` VARCHAR(12) NOT NULL CHECK (`任务状态` IN ('pending', 'running', 'succeeded', 'failed')),
    `警告信息` JSON NOT NULL,
    `开始时间` DATETIME(6),
    `结束时间` DATETIME(6),
    `创建时间` DATETIME(6) NOT NULL,
    INDEX `ix_GenerationTask_用户编号` (`用户编号`),
    FOREIGN KEY (`用户编号`) REFERENCES `User` (`用户编号`),
    FOREIGN KEY (`配置编号`) REFERENCES `AgentProfile` (`配置编号`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `TaskSource` (
    `来源记录编号` VARCHAR(32) PRIMARY KEY,
    `任务编号` VARCHAR(32) NOT NULL,
    `订阅编号` VARCHAR(32),
    `请求顺序` INT NOT NULL CHECK (`请求顺序` BETWEEN 1 AND 5),
    `源名称快照` TEXT NOT NULL,
    `源地址快照` VARCHAR(2048) COLLATE utf8mb4_bin NOT NULL,
    `采集结果` VARCHAR(8) NOT NULL CHECK (`采集结果` IN ('ok', 'error')),
    `采集条数` INT NOT NULL CHECK (`采集条数` >= 0),
    `错误说明` TEXT,
    UNIQUE (`任务编号`, `请求顺序`),
    FOREIGN KEY (`任务编号`) REFERENCES `GenerationTask` (`任务编号`) ON DELETE CASCADE,
    FOREIGN KEY (`订阅编号`) REFERENCES `RssSource` (`订阅编号`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `Article` (
    `文章编号` VARCHAR(32) PRIMARY KEY,
    `任务编号` VARCHAR(32) NOT NULL,
    `订阅编号` VARCHAR(32),
    `标题` VARCHAR(500) NOT NULL,
    `原文地址` TEXT NOT NULL,
    `来源名称` TEXT NOT NULL,
    `来源地址` VARCHAR(2048) COLLATE utf8mb4_bin,
    `发布时间` DATETIME(6),
    `订阅摘要` TEXT NOT NULL,
    `采集时间` DATETIME(6) NOT NULL,
    INDEX `ix_Article_任务编号` (`任务编号`),
    FOREIGN KEY (`任务编号`) REFERENCES `GenerationTask` (`任务编号`) ON DELETE CASCADE,
    FOREIGN KEY (`订阅编号`) REFERENCES `RssSource` (`订阅编号`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `Digest` (
    `清单编号` VARCHAR(32) PRIMARY KEY,
    `用户编号` VARCHAR(32) NOT NULL,
    `任务编号` VARCHAR(32) NOT NULL UNIQUE,
    `清单标题` VARCHAR(80) NOT NULL,
    `清单概览` TEXT NOT NULL,
    `实际模式` VARCHAR(8) NOT NULL CHECK (`实际模式` IN ('feed', 'ai')),
    `示例标记` BOOL NOT NULL,
    `生成时间` DATETIME(6) NOT NULL,
    INDEX ix_digest_recent (`用户编号`, `生成时间`),
    FOREIGN KEY (`用户编号`) REFERENCES `User` (`用户编号`),
    FOREIGN KEY (`任务编号`) REFERENCES `GenerationTask` (`任务编号`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `DigestItem` (
    `条目编号` VARCHAR(32) PRIMARY KEY,
    `清单编号` VARCHAR(32) NOT NULL,
    `文章编号` VARCHAR(32) NOT NULL,
    `标题快照` VARCHAR(500) NOT NULL,
    `链接快照` TEXT NOT NULL,
    `摘要` TEXT NOT NULL,
    `摘要类型` VARCHAR(8) NOT NULL CHECK (`摘要类型` IN ('feed', 'ai')),
    `入选理由` TEXT NOT NULL,
    `相关性评分` DOUBLE CHECK (`相关性评分` BETWEEN 0 AND 100),
    `展示位置` INT NOT NULL CHECK (`展示位置` BETWEEN 1 AND 20),
    UNIQUE (`清单编号`, `展示位置`),
    UNIQUE (`清单编号`, `文章编号`),
    FOREIGN KEY (`清单编号`) REFERENCES `Digest` (`清单编号`) ON DELETE CASCADE,
    FOREIGN KEY (`文章编号`) REFERENCES `Article` (`文章编号`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `ReadingRecord` (
    `记录编号` VARCHAR(32) PRIMARY KEY,
    `用户编号` VARCHAR(32) NOT NULL,
    `文章编号` VARCHAR(32),
    `标题快照` VARCHAR(500) NOT NULL,
    `原文地址` VARCHAR(2048) COLLATE utf8mb4_bin NOT NULL,
    `来源名称` VARCHAR(200) NOT NULL,
    `最近打开时间` DATETIME(6) NOT NULL,
    INDEX ix_reading_recent (`用户编号`, `最近打开时间`),
    UNIQUE KEY uq_reading_url (`用户编号`, (UNHEX(SHA2(`原文地址`, 256)))),
    FOREIGN KEY (`用户编号`) REFERENCES `User` (`用户编号`),
    FOREIGN KEY (`文章编号`) REFERENCES `Article` (`文章编号`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
