-- Ejecutar en el editor SQL de Supabase, una vez, con un proyecto nuevo.
BEGIN;
CREATE SCHEMA datachat;
REVOKE ALL ON SCHEMA datachat FROM PUBLIC, anon;
CREATE TABLE datachat.productos (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 usuario_id uuid NOT NULL DEFAULT auth.uid() REFERENCES auth.users(id) ON DELETE CASCADE,
 nombre varchar(200) NOT NULL CHECK (length(trim(nombre))>0), categoria varchar(200),
 precio numeric(12,2) NOT NULL CHECK (precio>=0), stock integer NOT NULL CHECK (stock>=0),
 fecha_registro date NOT NULL DEFAULT CURRENT_DATE, UNIQUE(usuario_id,id)
);
CREATE TABLE datachat.clientes (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 usuario_id uuid NOT NULL DEFAULT auth.uid() REFERENCES auth.users(id) ON DELETE CASCADE,
 nombre varchar(200) NOT NULL CHECK (length(trim(nombre))>0), correo varchar(200), telefono varchar(200),
 fecha_registro date NOT NULL DEFAULT CURRENT_DATE, UNIQUE(usuario_id,id)
);
CREATE TABLE datachat.ventas (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 usuario_id uuid NOT NULL DEFAULT auth.uid() REFERENCES auth.users(id) ON DELETE CASCADE,
 cliente_id bigint NOT NULL, producto_id bigint NOT NULL,
 cantidad integer NOT NULL CHECK (cantidad>0), precio_unitario numeric(12,2) NOT NULL CHECK(precio_unitario>=0),
 total numeric(22,2) GENERATED ALWAYS AS (cantidad * precio_unitario) STORED,
 fecha_venta date NOT NULL DEFAULT CURRENT_DATE,
 FOREIGN KEY(usuario_id,cliente_id) REFERENCES datachat.clientes(usuario_id,id),
 FOREIGN KEY(usuario_id,producto_id) REFERENCES datachat.productos(usuario_id,id)
);
CREATE TABLE datachat.historial (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 usuario_id uuid NOT NULL DEFAULT auth.uid() REFERENCES auth.users(id) ON DELETE CASCADE,
 instruccion text NOT NULL, consulta_sql text, tipo_operacion text NOT NULL,
 estado text NOT NULL CHECK (estado IN ('ejecutado','cancelado','error','aclaracion')),
 resultado jsonb NOT NULL DEFAULT '{}'::jsonb, fecha_hora timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE datachat.operaciones_pendientes (
 id uuid PRIMARY KEY, usuario_id uuid NOT NULL DEFAULT auth.uid() REFERENCES auth.users(id) ON DELETE CASCADE,
 instruccion text NOT NULL, operacion jsonb NOT NULL, expira timestamptz NOT NULL DEFAULT now()+interval '5 minutes'
);
CREATE TABLE datachat.demo_inicializada (
 usuario_id uuid PRIMARY KEY DEFAULT auth.uid() REFERENCES auth.users(id) ON DELETE CASCADE
);
-- Todas las tablas quedan aisladas por el usuario de la sesión.
DO $$ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['productos','clientes','ventas','historial','operaciones_pendientes','demo_inicializada'] LOOP
  EXECUTE format('ALTER TABLE datachat.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE datachat.%I FORCE ROW LEVEL SECURITY',t);
  EXECUTE format('CREATE POLICY propios ON datachat.%I FOR ALL TO authenticated USING (usuario_id = (SELECT auth.uid())) WITH CHECK (usuario_id = (SELECT auth.uid()))',t);
  EXECUTE format('REVOKE ALL ON datachat.%I FROM PUBLIC, anon, authenticated',t);
 END LOOP;
END $$;
GRANT USAGE ON SCHEMA datachat TO authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON datachat.productos,datachat.clientes,datachat.ventas TO authenticated;
GRANT SELECT, INSERT ON datachat.historial TO authenticated;
GRANT SELECT, INSERT, DELETE ON datachat.operaciones_pendientes TO authenticated;
GRANT SELECT, INSERT ON datachat.demo_inicializada TO authenticated;
GRANT USAGE, SELECT ON SEQUENCE datachat.productos_id_seq,datachat.clientes_id_seq,datachat.ventas_id_seq,datachat.historial_id_seq TO authenticated;
CREATE INDEX productos_usuario ON datachat.productos(usuario_id);
CREATE INDEX clientes_usuario ON datachat.clientes(usuario_id);
CREATE INDEX ventas_usuario ON datachat.ventas(usuario_id);
CREATE INDEX historial_usuario_fecha ON datachat.historial(usuario_id,fecha_hora DESC);
CREATE INDEX pendientes_usuario ON datachat.operaciones_pendientes(usuario_id,expira);
-- El trigger es SECURITY INVOKER: conserva RLS y opera en la misma transacción.
CREATE FUNCTION datachat.ajustar_stock_venta() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog,datachat AS $$
DECLARE diferencia integer; precio_actual numeric;
BEGIN
 IF TG_OP='DELETE' THEN
  UPDATE datachat.productos SET stock=stock+OLD.cantidad WHERE id=OLD.producto_id AND usuario_id=OLD.usuario_id;
  RETURN OLD;
 END IF;
 IF TG_OP='UPDATE' THEN
  IF NEW.producto_id<>OLD.producto_id OR NEW.usuario_id<>OLD.usuario_id OR NEW.precio_unitario<>OLD.precio_unitario THEN
   RAISE EXCEPTION 'No se puede cambiar el producto, propietario o precio histórico de una venta';
  END IF;
  diferencia:=NEW.cantidad-OLD.cantidad;
 ELSE
  diferencia:=NEW.cantidad;
 END IF;
 SELECT precio INTO precio_actual FROM datachat.productos WHERE id=NEW.producto_id AND usuario_id=NEW.usuario_id FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Producto no disponible'; END IF;
 UPDATE datachat.productos SET stock=stock-diferencia WHERE id=NEW.producto_id AND usuario_id=NEW.usuario_id AND stock>=diferencia;
 IF NOT FOUND THEN RAISE EXCEPTION 'Stock insuficiente'; END IF;
 IF TG_OP='INSERT' THEN NEW.precio_unitario:=precio_actual; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER ventas_stock BEFORE INSERT OR UPDATE OR DELETE ON datachat.ventas FOR EACH ROW EXECUTE FUNCTION datachat.ajustar_stock_venta();
REVOKE ALL ON FUNCTION datachat.ajustar_stock_venta() FROM PUBLIC;
-- Los datos de ejemplo se crean una sola vez, bajo solicitud de cada usuario.
CREATE FUNCTION datachat.cargar_demo() RETURNS boolean LANGUAGE plpgsql SET search_path=pg_catalog,datachat AS $$
DECLARE c bigint; p bigint;
BEGIN
 INSERT INTO datachat.demo_inicializada DEFAULT VALUES ON CONFLICT DO NOTHING;
 IF NOT FOUND THEN RETURN false; END IF;
 INSERT INTO datachat.productos(nombre,categoria,precio,stock) VALUES ('Teclado','Accesorios',75,20) RETURNING id INTO p;
 INSERT INTO datachat.productos(nombre,categoria,precio,stock) VALUES ('Mouse','Accesorios',45,15),('Audífonos','Audio',89,8),('Monitor','Pantallas',499,5);
 INSERT INTO datachat.clientes(nombre,correo) VALUES ('Cliente de ejemplo A','cliente-a@example.test') RETURNING id INTO c;
 INSERT INTO datachat.clientes(nombre,correo) VALUES ('Cliente de ejemplo B','cliente-b@example.test');
 INSERT INTO datachat.ventas(cliente_id,producto_id,cantidad) VALUES(c,p,2);
 RETURN true;
END $$;
REVOKE ALL ON FUNCTION datachat.cargar_demo() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION datachat.cargar_demo() TO authenticated;
COMMIT;
