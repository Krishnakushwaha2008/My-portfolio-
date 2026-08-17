-- ============================================================
-- database.sql
-- Online Quiz & Examination System - MySQL schema + sample data
-- ------------------------------------------------------------
-- HOW TO RUN:
--   1. Open MySQL command line or MySQL Workbench.
--   2. Run:  SOURCE /full/path/to/database.sql;
--      (or copy-paste the whole file into a query window and execute)
-- ============================================================

-- Create and select the database
CREATE DATABASE IF NOT EXISTS online_quiz_system
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE online_quiz_system;

-- Drop tables if they already exist (so you can re-run this file cleanly).
-- Order matters because of foreign keys (children first).
DROP TABLE IF EXISTS answers;
DROP TABLE IF EXISTS results;
DROP TABLE IF EXISTS questions;
DROP TABLE IF EXISTS quizzes;
DROP TABLE IF EXISTS users;

-- ------------------------------------------------------------
-- Table: users  (both students and admins live here)
-- ------------------------------------------------------------
CREATE TABLE users (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100)  NOT NULL,
    email       VARCHAR(150)  NOT NULL UNIQUE,
    password    VARCHAR(255)  NOT NULL,          -- stores a HASH, never plain text
    role        ENUM('student', 'admin') NOT NULL DEFAULT 'student',
    created_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
-- Table: quizzes
-- ------------------------------------------------------------
CREATE TABLE quizzes (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    title         VARCHAR(200) NOT NULL,
    description   TEXT,
    category      VARCHAR(100),
    duration      INT NOT NULL DEFAULT 10,       -- duration in MINUTES
    total_marks   INT NOT NULL DEFAULT 0,
    passing_marks INT NOT NULL DEFAULT 0,
    created_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
-- Table: questions
-- ------------------------------------------------------------
CREATE TABLE questions (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    quiz_id        INT NOT NULL,
    question_text  TEXT NOT NULL,
    option_a       VARCHAR(255) NOT NULL,
    option_b       VARCHAR(255) NOT NULL,
    option_c       VARCHAR(255) NOT NULL,
    option_d       VARCHAR(255) NOT NULL,
    correct_answer CHAR(1) NOT NULL,             -- one of 'A','B','C','D'
    marks          INT NOT NULL DEFAULT 1,
    CONSTRAINT fk_questions_quiz
        FOREIGN KEY (quiz_id) REFERENCES quizzes(id)
        ON DELETE CASCADE
);

-- ------------------------------------------------------------
-- Table: results  (one row per quiz attempt)
-- ------------------------------------------------------------
CREATE TABLE results (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    user_id      INT NOT NULL,
    quiz_id      INT NOT NULL,
    score        INT NOT NULL DEFAULT 0,         -- marks obtained
    total_marks  INT NOT NULL DEFAULT 0,
    percentage   DECIMAL(5,2) NOT NULL DEFAULT 0,
    status       ENUM('Pass', 'Fail') NOT NULL DEFAULT 'Fail',
    attempted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_results_user
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_results_quiz
        FOREIGN KEY (quiz_id) REFERENCES quizzes(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------
-- Table: answers  (stores each answer the student selected)
-- ------------------------------------------------------------
CREATE TABLE answers (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    result_id       INT NOT NULL,
    question_id     INT NOT NULL,
    selected_answer CHAR(1),                     -- 'A'..'D' or NULL if unanswered
    is_correct      TINYINT(1) NOT NULL DEFAULT 0,
    CONSTRAINT fk_answers_result
        FOREIGN KEY (result_id) REFERENCES results(id) ON DELETE CASCADE,
    CONSTRAINT fk_answers_question
        FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE
);

-- ============================================================
-- SAMPLE DATA
-- ------------------------------------------------------------
-- NOTE: The password values below are Werkzeug PBKDF2 hashes.
--   Admin login  -> email: admin@quiz.com    password: admin123
--   Student login-> email: student@quiz.com  password: student123
-- These hashes were generated with werkzeug.security.generate_password_hash.
-- (You can also just register a brand new student from the website.)
-- ============================================================

INSERT INTO users (name, email, password, role) VALUES
('System Admin', 'admin@quiz.com',
 'pbkdf2:sha256:600000$9d1a3fa697ae2548$f307e5df3d4546620c7e1ba0b84ef35c87bd8ccdf9a2dc349813e81ea7ff4abc',
 'admin'),
('Demo Student', 'student@quiz.com',
 'pbkdf2:sha256:600000$3ecdc48399f85504$ca778d14fd6c85e40c98f77f57afc4c2422a90c964d4f0055c8654ec53899496',
 'student');

-- ------------------------------------------------------------
-- Quiz 1: Python Basics
-- ------------------------------------------------------------
INSERT INTO quizzes (title, description, category, duration, total_marks, passing_marks) VALUES
('Python Basics', 'Test your fundamental knowledge of the Python programming language.', 'Python', 10, 10, 4);

SET @python_quiz = LAST_INSERT_ID();

INSERT INTO questions (quiz_id, question_text, option_a, option_b, option_c, option_d, correct_answer, marks) VALUES
(@python_quiz, 'Which keyword is used to define a function in Python?', 'func', 'def', 'function', 'define', 'B', 1),
(@python_quiz, 'What is the correct file extension for Python files?', '.py', '.pt', '.python', '.pyt', 'A', 1),
(@python_quiz, 'Which of these is a valid Python data type?', 'integer', 'char', 'list', 'real', 'C', 1),
(@python_quiz, 'How do you start a single-line comment in Python?', '//', '#', '<!--', '--', 'B', 1),
(@python_quiz, 'What does the len() function do?', 'Returns the largest item', 'Returns the length of an object', 'Sorts a list', 'Deletes an item', 'B', 1),
(@python_quiz, 'Which operator is used for exponentiation?', '^', '**', '//', '%%', 'B', 1),
(@python_quiz, 'What is the output of: print(type([]))?', "<class 'list'>", "<class 'dict'>", "<class 'set'>", "<class 'tuple'>", 'A', 1),
(@python_quiz, 'Which method adds an item to the end of a list?', 'add()', 'insert()', 'append()', 'push()', 'C', 1),
(@python_quiz, 'How do you create a variable named x with value 5?', 'x = 5', 'int x = 5', 'var x = 5', 'let x = 5', 'A', 1),
(@python_quiz, 'Which of these is used to handle exceptions?', 'try/except', 'catch/throw', 'do/while', 'begin/rescue', 'A', 1);

-- ------------------------------------------------------------
-- Quiz 2: HTML & CSS Fundamentals
-- ------------------------------------------------------------
INSERT INTO quizzes (title, description, category, duration, total_marks, passing_marks) VALUES
('HTML & CSS Fundamentals', 'Basics of building and styling web pages with HTML5 and CSS3.', 'HTML/CSS', 10, 10, 4);

SET @web_quiz = LAST_INSERT_ID();

INSERT INTO questions (quiz_id, question_text, option_a, option_b, option_c, option_d, correct_answer, marks) VALUES
(@web_quiz, 'What does HTML stand for?', 'Hyper Text Markup Language', 'High Text Machine Language', 'Hyperlinks Text Mark Language', 'Home Tool Markup Language', 'A', 1),
(@web_quiz, 'Which tag is used for the largest heading?', '<h6>', '<heading>', '<h1>', '<head>', 'C', 1),
(@web_quiz, 'Which CSS property changes text color?', 'font-color', 'text-color', 'color', 'foreground', 'C', 1),
(@web_quiz, 'How do you link an external CSS file?', '<style src>', '<link rel="stylesheet">', '<css>', '<script>', 'B', 1),
(@web_quiz, 'Which HTML tag creates a hyperlink?', '<a>', '<link>', '<href>', '<url>', 'A', 1),
(@web_quiz, 'Which property controls spacing INSIDE an element?', 'margin', 'padding', 'border', 'spacing', 'B', 1),
(@web_quiz, 'What is the correct HTML for inserting an image?', '<img href="x.jpg">', '<image src="x.jpg">', '<img src="x.jpg">', '<picture>x.jpg</picture>', 'C', 1),
(@web_quiz, 'Which CSS unit is relative to the root font size?', 'px', 'em', 'rem', 'pt', 'C', 1),
(@web_quiz, 'Which tag creates an unordered list?', '<ol>', '<ul>', '<list>', '<li>', 'B', 1),
(@web_quiz, 'What does the CSS "display: flex" enable?', 'Grid layout', 'Flexbox layout', 'Floating', 'Table layout', 'B', 1);

-- ------------------------------------------------------------
-- Quiz 3: Data Structures
-- ------------------------------------------------------------
INSERT INTO quizzes (title, description, category, duration, total_marks, passing_marks) VALUES
('Data Structures', 'Core concepts of common data structures used in computer science.', 'Data Structures', 12, 10, 5);

SET @ds_quiz = LAST_INSERT_ID();

INSERT INTO questions (quiz_id, question_text, option_a, option_b, option_c, option_d, correct_answer, marks) VALUES
(@ds_quiz, 'Which data structure uses FIFO order?', 'Stack', 'Queue', 'Tree', 'Graph', 'B', 1),
(@ds_quiz, 'Which data structure uses LIFO order?', 'Queue', 'Array', 'Stack', 'Heap', 'C', 1),
(@ds_quiz, 'What is the time complexity of accessing an array element by index?', 'O(1)', 'O(n)', 'O(log n)', 'O(n^2)', 'A', 1),
(@ds_quiz, 'A binary tree node has at most how many children?', '1', '2', '3', 'Unlimited', 'B', 1),
(@ds_quiz, 'Which structure is best for implementing recursion internally?', 'Queue', 'Stack', 'Array', 'Graph', 'B', 1),
(@ds_quiz, 'What is a leaf node in a tree?', 'The root', 'A node with no children', 'A node with two children', 'The tallest node', 'B', 1),
(@ds_quiz, 'Which search algorithm needs a sorted array?', 'Linear search', 'Binary search', 'Hashing', 'DFS', 'B', 1),
(@ds_quiz, 'What does a hash table primarily provide?', 'Sorted data', 'Fast key-based lookup', 'Fixed size', 'Ordered traversal', 'B', 1),
(@ds_quiz, 'Which structure represents nodes connected by edges?', 'Array', 'Graph', 'Stack', 'Queue', 'B', 1),
(@ds_quiz, 'What is the worst-case time complexity of linear search?', 'O(1)', 'O(log n)', 'O(n)', 'O(n log n)', 'C', 1);
