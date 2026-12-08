-- 适用于已有 users 表的 Sight 数据库；先选择目标数据库，再执行本脚本。
-- 仅新增阅读记录表，保留现有用户、会话和清单，不将已有清单伪造为已读文章。
CREATE TABLE IF NOT EXISTS article_read_records (
    id VARCHAR(32) NOT NULL PRIMARY KEY,
    user_id VARCHAR(32) NOT NULL,
    title VARCHAR(500) NOT NULL,
    url VARCHAR(2048) NOT NULL,
    url_hash VARCHAR(64) NOT NULL,
    source VARCHAR(200) NOT NULL,
    read_at DATETIME NOT NULL,
    CONSTRAINT uq_article_read_user_url UNIQUE (user_id, url_hash),
    INDEX ix_article_read_records_user_id (user_id),
    FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
