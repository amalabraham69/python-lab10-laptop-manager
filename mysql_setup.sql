CREATE DATABASE IF NOT EXISTS laptop_db;
USE laptop_db;

CREATE TABLE IF NOT EXISTS laptops (
    laptop_id INT PRIMARY KEY,
    company VARCHAR(50) NOT NULL,
    product VARCHAR(150) NOT NULL,
    type_name VARCHAR(50) NOT NULL,
    inches DECIMAL(4,1) NOT NULL,
    screen_resolution VARCHAR(100) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS laptop_specs (
    laptop_id INT PRIMARY KEY,
    cpu VARCHAR(150) NOT NULL,
    ram VARCHAR(20) NOT NULL,
    memory VARCHAR(100) NOT NULL,
    gpu VARCHAR(150) NOT NULL,
    FOREIGN KEY (laptop_id) REFERENCES laptops(laptop_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;
