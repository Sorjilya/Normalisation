-- Защита AB->C триггерами (без блокировок): уязвима к гонкам при READ COMMITTED.
CREATE FUNCTION chk_s2() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE nb int;
BEGIN
  SELECT b INTO nb FROM s1 WHERE c = NEW.c;
  IF EXISTS (SELECT 1 FROM s2 x JOIN s1 y ON y.c = x.c
             WHERE x.a = NEW.a AND x.c <> NEW.c AND y.b = nb) THEN
    RAISE EXCEPTION 'FD AB->C violated: a=%, b=%, c=%', NEW.a, nb, NEW.c
      USING ERRCODE = '23514';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER s2_fd BEFORE INSERT OR UPDATE OF a, c ON s2
  FOR EACH ROW EXECUTE FUNCTION chk_s2();

CREATE FUNCTION chk_s1() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.b IS DISTINCT FROM OLD.b AND EXISTS (
       SELECT 1 FROM s2 x1
       JOIN s2 x2 ON x2.a = x1.a AND x2.c <> x1.c
       JOIN s1 y  ON y.c = x2.c
       WHERE x1.c = NEW.c AND y.b = NEW.b) THEN
    RAISE EXCEPTION 'FD AB->C would be violated by change of b for c=%', NEW.c
      USING ERRCODE = '23514';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER s1_fd BEFORE UPDATE OF b ON s1
  FOR EACH ROW EXECUTE FUNCTION chk_s1();
