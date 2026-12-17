-- Вариант «3НФ»: одна таблица R(A,B,C), ФЗ: AB->C, C->B. Ключи {A,B} и {A,C}.
CREATE EXTENSION IF NOT EXISTS btree_gist SCHEMA public;
CREATE TABLE r3 (
  a int NOT NULL,
  b int NOT NULL,
  c int NOT NULL,
  PRIMARY KEY (a, b),                                   -- AB -> C
  CONSTRAINT r3_c_determines_b                          -- C -> B (ключом не выразить)
    EXCLUDE USING gist (c WITH =, b WITH <>) DEFERRABLE INITIALLY IMMEDIATE
);
