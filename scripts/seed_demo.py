"""Carga datos ficticios en la cuenta de demostración (modo invitado).

Se puede ejecutar varias veces: solo inserta los registros que aún no existen.
Uso: python scripts/seed_demo.py
"""
import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.config import setting  # noqa: E402

DEMO_USER_ID = setting('DEMO_USER_ID', '00000000-0000-4000-8000-00000000da7a')

# nombre, categoría, precio (S/), stock final deseado
PRODUCTOS = [
    ('Teclado mecánico Redragon Kumara', 'Accesorios', 159.90, 18), ('Mouse inalámbrico Logitech M185', 'Accesorios', 49.90, 35),
    ('Mouse gamer Razer DeathAdder', 'Gaming', 189.00, 12), ('Pad mouse XL antideslizante', 'Accesorios', 39.90, 40),
    ('Audífonos Sony WH-CH520', 'Audio', 219.00, 9), ('Audífonos in-ear JBL Tune 110', 'Audio', 59.90, 4),
    ('Parlante Bluetooth JBL Flip 6', 'Audio', 499.00, 6), ('Micrófono USB HyperX SoloCast', 'Audio', 249.00, 3),
    ('Monitor LG 24" Full HD', 'Pantallas', 549.00, 7), ('Monitor Samsung 27" curvo', 'Pantallas', 899.00, 5),
    ('Monitor Asus 32" 4K', 'Pantallas', 1799.00, 2), ('Laptop Lenovo IdeaPad 3', 'Computadoras', 2299.00, 6),
    ('Laptop HP Pavilion 15', 'Computadoras', 2899.00, 4), ('Laptop Asus TUF Gaming F15', 'Computadoras', 4199.00, 3),
    ('Mini PC Intel NUC', 'Computadoras', 1899.00, 5), ('Disco SSD Kingston 480 GB', 'Almacenamiento', 129.00, 25),
    ('Disco SSD NVMe Samsung 1 TB', 'Almacenamiento', 349.00, 14), ('Disco externo Seagate 2 TB', 'Almacenamiento', 299.00, 10),
    ('Memoria USB SanDisk 64 GB', 'Almacenamiento', 29.90, 60), ('Router TP-Link Archer C6', 'Redes', 169.00, 11),
    ('Switch TP-Link 8 puertos', 'Redes', 99.00, 13), ('Repetidor WiFi Xiaomi', 'Redes', 69.90, 2),
    ('Impresora Epson EcoTank L3250', 'Impresión', 789.00, 6), ('Tinta Epson 544 negra', 'Impresión', 39.00, 45),
    ('Webcam Logitech C920', 'Accesorios', 329.00, 8), ('Silla gamer Cougar Armor One', 'Gaming', 899.00, 3),
    ('Control Xbox inalámbrico', 'Gaming', 279.00, 10), ('Tablet Samsung Galaxy Tab A9', 'Tablets', 799.00, 7),
    ('Cargador USB-C 65 W', 'Accesorios', 89.90, 22), ('Cable HDMI 2.1 de 2 m', 'Accesorios', 34.90, 50),
]
CLIENTES = [
    'María Fernanda Quispe', 'José Luis Ramírez', 'Ana Lucía Torres', 'Carlos Alberto Mendoza', 'Rosa Elena Huamán',
    'Jorge Andrés Castillo', 'Lucía Valeria Flores', 'Miguel Ángel Rojas', 'Carmen Rosa Vargas', 'Luis Enrique Chávez',
    'Patricia Sofía Gutiérrez', 'Diego Alonso Paredes', 'Valeria Isabel Salazar', 'Fernando José Medina', 'Gabriela Inés Castro',
    'Ricardo Martín Silva', 'Daniela Paola Reyes', 'Andrés Felipe Morales', 'Claudia Beatriz Ortiz', 'Renato César Aguilar',
    'Camila Alejandra Ríos', 'Sebastián Tomás León', 'Milagros Del Pilar Cruz', 'Kevin Josué Navarro', 'Ximena Antonella Vega',
]
START = date(2026, 6, 15)
END = date(2026, 12, 10)


def slug(nombre):
    table = str.maketrans('áéíóúñÁÉÍÓÚÑ', 'aeiounAEIOUN')
    partes = nombre.translate(table).lower().split()
    return f'{partes[0]}.{partes[-1]}'


def plan_ventas(rng):
    """Genera ventas deterministas: más actividad en el mes actual y sin combinaciones repetidas."""
    ventas, vistas = [], set()
    sin_ventas = {'Repetidor WiFi Xiaomi', 'Tinta Epson 544 negra'}  # disponibles para demostrar DELETE
    vendibles = [p for p in PRODUCTOS if p[0] not in sin_ventas]
    pesos = [3 if p[2] < 200 else 2 if p[2] < 900 else 1 for p in vendibles]
    dias = (END - START).days
    while len(ventas) < 90:
        producto = rng.choices(vendibles, pesos)[0][0]
        cliente = rng.choice(CLIENTES)
        fecha = END - timedelta(days=rng.randint(0, 9)) if len(ventas) < 20 else START + timedelta(days=rng.randint(0, dias))
        cantidad = rng.choice([1, 1, 1, 2, 2, 3]) if producto not in ('Memoria USB SanDisk 64 GB', 'Cable HDMI 2.1 de 2 m') else rng.randint(2, 6)
        clave = (producto, cliente, fecha)
        if clave in vistas:
            continue
        vistas.add(clave)
        ventas.append((cliente, producto, cantidad, fecha))
    return ventas


def main():
    import psycopg
    url = setting('DATABASE_URL')
    if not url:
        raise SystemExit('Falta DATABASE_URL en .env.')
    rng = random.Random(2026)
    ventas = plan_ventas(rng)
    vendido = {}
    for _, producto, cantidad, _ in ventas:
        vendido[producto] = vendido.get(producto, 0) + cantidad
    with psycopg.connect(url, prepare_threshold=None) as conn, conn.cursor() as cur:
        cur.execute(
            """INSERT INTO auth.users (id, aud, role, email, raw_app_meta_data, raw_user_meta_data, created_at, updated_at)
               VALUES (%s, 'authenticated', 'authenticated', 'demo@datachat.invalid', '{"provider":"demo"}', %s::jsonb, now(), now())
               ON CONFLICT (id) DO NOTHING""",
            (DEMO_USER_ID, json.dumps({'name': 'Invitado'})))
        cur.execute('SET LOCAL ROLE authenticated')
        cur.execute("SELECT set_config('request.jwt.claim.sub', %s, true), set_config('request.jwt.claims', %s, true)",
                    (DEMO_USER_ID, json.dumps({'sub': DEMO_USER_ID, 'role': 'authenticated'})))
        cur.execute('INSERT INTO datachat.demo_inicializada DEFAULT VALUES ON CONFLICT DO NOTHING')
        nuevos = {'productos': 0, 'clientes': 0, 'ventas': 0}
        for i, (nombre, categoria, precio, stock_final) in enumerate(PRODUCTOS):
            registro = START - timedelta(days=60 - i * 2)
            cur.execute(
                """INSERT INTO datachat.productos (nombre, categoria, precio, stock, fecha_registro)
                   SELECT %s, %s, %s, %s, %s WHERE NOT EXISTS (SELECT 1 FROM datachat.productos WHERE nombre = %s)""",
                (nombre, categoria, precio, stock_final + vendido.get(nombre, 0), registro, nombre))
            nuevos['productos'] += cur.rowcount
        for i, nombre in enumerate(CLIENTES):
            correo = f'{slug(nombre)}@example.com'
            telefono = f'9{rng.randint(10, 99)} {rng.randint(100, 999)} {rng.randint(100, 999)}'
            cur.execute(
                """INSERT INTO datachat.clientes (nombre, correo, telefono, fecha_registro)
                   SELECT %s, %s, %s, %s WHERE NOT EXISTS (SELECT 1 FROM datachat.clientes WHERE correo = %s)""",
                (nombre, correo, telefono, START - timedelta(days=45 - i), correo))
            nuevos['clientes'] += cur.rowcount
        for cliente, producto, cantidad, fecha in sorted(ventas, key=lambda v: v[3]):
            cur.execute(
                """INSERT INTO datachat.ventas (cliente_id, producto_id, cantidad, fecha_venta)
                   SELECT c.id, p.id, %s, %s FROM datachat.clientes c, datachat.productos p
                   WHERE c.correo = %s AND p.nombre = %s
                     AND NOT EXISTS (SELECT 1 FROM datachat.ventas v WHERE v.cliente_id = c.id AND v.producto_id = p.id AND v.fecha_venta = %s)""",
                (cantidad, fecha, f'{slug(cliente)}@example.com', producto, fecha))
            nuevos['ventas'] += cur.rowcount
        cur.execute('SELECT (SELECT COUNT(*) FROM datachat.productos), (SELECT COUNT(*) FROM datachat.clientes), (SELECT COUNT(*) FROM datachat.ventas)')
        total = cur.fetchone()
    print('Insertados ahora:', nuevos)
    print(f'Total en la cuenta de demostración: productos={total[0]}, clientes={total[1]}, ventas={total[2]}')


if __name__ == '__main__':
    main()
