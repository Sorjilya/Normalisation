-- Защита через вспомогательную таблицу S_AB(A,B,C) с PRIMARY KEY (A,B): фактически денормализация.
CREATE TABLE s_ab (
  a int NOT NULL, b int NOT NULL, c int NOT NULL,
  PRIMARY KEY (a, b)                                    -- AB -> C
);
CREATE INDEX s_ab_c_idx ON s_ab (c);

CREATE FUNCTION ab_ins() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO s_ab (a, b, c) SELECT NEW.a, b, NEW.c FROM s1 WHERE c = NEW.c;
  RETURN NULL;
END $$;
CREATE TRIGGER s2_ab_ins AFTER INSERT ON s2 FOR EACH ROW EXECUTE FUNCTION ab_ins();

CREATE FUNCTION ab_del() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  DELETE FROM s_ab WHERE a = OLD.a AND c = OLD.c;
  RETURN NULL;
END $$;
CREATE TRIGGER s2_ab_del AFTER DELETE ON s2 FOR EACH ROW EXECUTE FUNCTION ab_del();

CREATE FUNCTION ab_upd_b() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  UPDATE s_ab SET b = NEW.b WHERE c = NEW.c;
  RETURN NULL;
END $$;
CREATE TRIGGER s1_ab_upd AFTER UPDATE OF b ON s1
  FOR EACH ROW WHEN (OLD.b IS DISTINCT FROM NEW.b) EXECUTE FUNCTION ab_upd_b();
