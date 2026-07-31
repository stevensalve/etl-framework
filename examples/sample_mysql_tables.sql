-- Sample MySQL tables used throughout the documentation and tests.
-- These are illustrative business tables, not tied to any real system.

CREATE TABLE IF NOT EXISTS city_master (
    id              BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    city_code       VARCHAR(32)  NOT NULL UNIQUE,
    city_name       VARCHAR(128) NOT NULL,
    state_name      VARCHAR(128) NOT NULL,
    country_name    VARCHAR(128) NOT NULL,
    status          TINYINT      NOT NULL DEFAULT 1,
    created_time    DATETIME     NOT NULL,
    modified_time   DATETIME     NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS category_master (
    id              BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    category_code   VARCHAR(32)  NOT NULL UNIQUE,
    category_name   VARCHAR(128) NOT NULL,
    description     VARCHAR(512),
    status          TINYINT      NOT NULL DEFAULT 1,
    created_time    DATETIME     NOT NULL,
    modified_time   DATETIME     NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS student_master (
    id              BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    student_code    VARCHAR(32)  NOT NULL UNIQUE,
    first_name      VARCHAR(128) NOT NULL,
    last_name       VARCHAR(128) NOT NULL,
    email           VARCHAR(255) NOT NULL,
    city_id         BIGINT UNSIGNED,
    category_id     BIGINT UNSIGNED,
    status          TINYINT      NOT NULL DEFAULT 1,
    created_time    DATETIME     NOT NULL,
    modified_time   DATETIME     NOT NULL,
    KEY idx_city_id (city_id),
    KEY idx_category_id (category_id),
    KEY idx_modified_time (modified_time),
    CONSTRAINT fk_student_city FOREIGN KEY (city_id) REFERENCES city_master (id),
    CONSTRAINT fk_student_category FOREIGN KEY (category_id) REFERENCES category_master (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
