from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta, timezone

from .db import connect, verify_password, _password_hash

LIMA_TIMEZONE = timezone(timedelta(hours=-5))


class AppError(ValueError):
    """Error de negocio que se puede mostrar al usuario."""


def authenticate(username: str, password: str):
    with connect() as db:
        row = db.execute("SELECT * FROM users WHERE username = ?", (username.strip(),)).fetchone()
    return row if row and verify_password(password, row["password_hash"]) else None


def change_password(user_id: int, current: str, new: str) -> None:
    if len(new) < 8:
        raise AppError("La nueva contraseña debe tener al menos 8 caracteres.")
    with connect() as db:
        row = db.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row or not verify_password(current, row["password_hash"]):
            raise AppError("La contraseña actual no es correcta.")
        db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (_password_hash(new), user_id))


def list_products(search: str = "", include_inactive: bool = False):
    q = f"%{search.strip()}%"
    with connect() as db:
        return db.execute(
            "SELECT * FROM products WHERE (? OR active = 1) AND (code LIKE ? OR name LIKE ?) ORDER BY name",
            (include_inactive, q, q),
        ).fetchall()


def save_product(code: str, name: str, description: str, price: float, stock: int, product_id=None):
    code, name = code.strip(), name.strip()
    if not code or not name:
        raise AppError("El código y el nombre del producto son obligatorios.")
    if price < 0 or stock < 0:
        raise AppError("El precio y el stock no pueden ser negativos.")
    with connect() as db:
        try:
            if product_id:
                old = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
                if not old:
                    raise AppError("El producto ya no existe.")
                delta = stock - old["stock"]
                db.execute(
                    "UPDATE products SET code=?, name=?, description=?, price=?, stock=? WHERE id=?",
                    (code, name, description.strip(), price, stock, product_id),
                )
                if delta > 0:
                    db.execute(
                        "INSERT INTO inventory_movements(product_id, product_code, product_name, movement_type, quantity, note) VALUES (?,?,?,'ENTRADA',?,?)",
                        (product_id, code, name, delta, "Ajuste al editar producto"),
                    )
                elif delta < 0:
                    raise AppError("No reduzcas stock editando el producto. Registra las ventas para mantener la trazabilidad.")
            else:
                cur = db.execute(
                    "INSERT INTO products(code,name,description,price,stock) VALUES (?,?,?,?,?)",
                    (code, name, description.strip(), price, stock),
                )
                if stock:
                    db.execute(
                        "INSERT INTO inventory_movements(product_id, product_code, product_name, movement_type, quantity, note) VALUES (?,?,?,'ENTRADA',?,?)",
                        (cur.lastrowid, code, name, stock, "Stock inicial"),
                    )
        except sqlite3.IntegrityError as exc:
            raise AppError("Ese código ya existe.") from exc


def add_stock(product_id: int, quantity: int, note: str):
    if quantity <= 0:
        raise AppError("La cantidad debe ser mayor que cero.")
    with connect() as db:
        product = db.execute("SELECT * FROM products WHERE id=? AND active=1", (product_id,)).fetchone()
        if not product:
            raise AppError("Selecciona un producto activo.")
        db.execute("UPDATE products SET stock=stock+? WHERE id=?", (quantity, product_id))
        db.execute(
            "INSERT INTO inventory_movements(product_id,product_code,product_name,movement_type,quantity,note) VALUES (?,?,?,'ENTRADA',?,?)",
            (product_id, product["code"], product["name"], quantity, note.strip() or "Reposición de stock"),
        )


def deactivate_product(product_id: int):
    with connect() as db:
        db.execute("UPDATE products SET active=0 WHERE id=?", (product_id,))


def list_customers(search: str = ""):
    q = f"%{search.strip()}%"
    with connect() as db:
        return db.execute("SELECT * FROM customers WHERE document LIKE ? OR name LIKE ? OR address LIKE ? ORDER BY name", (q, q, q)).fetchall()


def save_customer(document: str, name: str, phone: str, customer_id=None, address: str = ""):
    document, name = document.strip(), name.strip()
    if not document or not name:
        raise AppError("El documento y el nombre del cliente son obligatorios.")
    if not (document.isdigit() and len(document) in (8, 11)):
        raise AppError("El DNI debe tener 8 dígitos o el RUC 11.")
    with connect() as db:
        try:
            if customer_id:
                db.execute("UPDATE customers SET document=?,name=?,address=?,phone=? WHERE id=?", (document,name,address.strip(),phone.strip(),customer_id))
            else:
                db.execute("INSERT INTO customers(document,name,address,phone) VALUES (?,?,?,?)", (document,name,address.strip(),phone.strip()))
        except sqlite3.IntegrityError as exc:
            raise AppError("Ya existe un cliente con ese documento.") from exc


def _next_receipt(db):
    db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES ('receipt_sequence','0')")
    n = int(db.execute("SELECT value FROM settings WHERE key='receipt_sequence'").fetchone()[0]) + 1
    db.execute("UPDATE settings SET value=? WHERE key='receipt_sequence'", (str(n),))
    return f"B001-{n:08d}"


def register_sale(customer_id, items: list[tuple[int, int]], user_id: int):
    if not items:
        raise AppError("Agrega al menos un producto a la venta.")
    with connect() as db:
        db.execute("BEGIN IMMEDIATE")
        customer = db.execute("SELECT * FROM customers WHERE id=?", (customer_id,)).fetchone() if customer_id else None
        customer_name = customer["name"] if customer else "Cliente ocasional"
        lines, total = [], 0.0
        for product_id, quantity in items:
            if quantity <= 0:
                raise AppError("La cantidad debe ser mayor que cero.")
            product = db.execute("SELECT * FROM products WHERE id=? AND active=1", (product_id,)).fetchone()
            if not product:
                raise AppError("Uno de los productos ya no está disponible.")
            if product["stock"] < quantity:
                raise AppError(f"Stock insuficiente para {product['name']}. Disponible: {product['stock']}.")
            line_total = round(product["price"] * quantity, 2)
            lines.append((product, quantity, line_total))
            total += line_total
        receipt = _next_receipt(db)
        cur = db.execute(
            "INSERT INTO sales(receipt_number,customer_id,customer_name,total,user_id) VALUES (?,?,?,?,?)",
            (receipt, customer_id, customer_name, round(total,2), user_id),
        )
        sale_id = cur.lastrowid
        for product, quantity, line_total in lines:
            db.execute(
                "INSERT INTO sale_items(sale_id,product_id,product_code,product_name,quantity,unit_price,line_total) VALUES (?,?,?,?,?,?,?)",
                (sale_id,product["id"],product["code"],product["name"],quantity,product["price"],line_total),
            )
            db.execute("UPDATE products SET stock=stock-? WHERE id=?", (quantity, product["id"]))
            db.execute(
                "INSERT INTO inventory_movements(product_id,product_code,product_name,movement_type,quantity,note,sale_id) VALUES (?,?,?,'VENTA',?,?,?)",
                (product["id"],product["code"],product["name"],quantity,receipt,sale_id),
            )
        return receipt


def list_sales(search: str = ""):
    q = f"%{search.strip()}%"
    with connect() as db:
        return db.execute(
            "SELECT id, receipt_number, customer_id, customer_name, total, "
            "datetime(sold_at, '-5 hours') AS sold_at, user_id FROM sales "
            "WHERE receipt_number LIKE ? OR customer_name LIKE ? ORDER BY sales.sold_at DESC LIMIT 500", (q,q)
        ).fetchall()


def sale_details(sale_id: int):
    with connect() as db:
        sale = db.execute(
            "SELECT id, receipt_number, customer_id, customer_name, total, "
            "datetime(sold_at, '-5 hours') AS sold_at, user_id FROM sales WHERE id=?", (sale_id,)
        ).fetchone()
        items = db.execute("SELECT * FROM sale_items WHERE sale_id=? ORDER BY id", (sale_id,)).fetchall()
        return sale, items


def report_summary(day: date | None = None):
    day = day or datetime.now(LIMA_TIMEZONE).date()
    with connect() as db:
        daily = db.execute("SELECT COUNT(*) n, COALESCE(SUM(total),0) total FROM sales WHERE date(sold_at, '-5 hours')=?", (day.isoformat(),)).fetchone()
        monthly = db.execute("SELECT COUNT(*) n, COALESCE(SUM(total),0) total FROM sales WHERE strftime('%Y-%m',datetime(sold_at, '-5 hours'))=?", (day.strftime('%Y-%m'),)).fetchone()
        top = db.execute("SELECT product_name,SUM(quantity) quantity,SUM(line_total) total FROM sale_items JOIN sales ON sales.id=sale_items.sale_id WHERE strftime('%Y-%m',datetime(sales.sold_at, '-5 hours'))=? GROUP BY product_name ORDER BY quantity DESC LIMIT 10", (day.strftime('%Y-%m'),)).fetchall()
        stock = db.execute("SELECT code,name,stock FROM products WHERE active=1 ORDER BY stock,name").fetchall()
        return daily, monthly, top, stock


def list_movements(search: str = ""):
    q = f"%{search.strip()}%"
    with connect() as db:
        return db.execute("SELECT id,product_id,product_code,product_name,movement_type,quantity,note,sale_id,datetime(moved_at, '-5 hours') AS moved_at FROM inventory_movements WHERE product_code LIKE ? OR product_name LIKE ? OR note LIKE ? ORDER BY inventory_movements.moved_at DESC LIMIT 500", (q,q,q)).fetchall()
