-- Вариант «НФБК»: S1(C,B) и S2(A,C). C->B обеспечен ключом S1; AB->C не обеспечен ничем.
CREATE TABLE s1 (c int PRIMARY KEY, b int NOT NULL);
CREATE TABLE s2 (
  a int NOT NULL,
  c int NOT NULL REFERENCES s1 (c),
  PRIMARY KEY (a, c)
);
CREATE INDEX s2_c_idx ON s2 (c);
