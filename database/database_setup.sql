CREATE DATABASE IF NOT EXISTS trivia_game
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'trivia_user'@'localhost'
    IDENTIFIED by 'Team6!';

GRANT ALL PRIVILEGES ON trivia_game.* to 'trivia_user'@'localhost';

FLUSH PRIVILEGES;