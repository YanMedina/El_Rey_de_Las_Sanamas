# Sistema de ventas e inventario — El Rey de las Sábanas

Aplicación de escritorio local para registrar productos, clientes y ventas; emitir boletas internas; controlar existencias y consultar reportes. Los datos se guardan en SQLite en `data/rey_sabanas.db`. No requiere internet ni paquetes externos.

## Estructura del proyecto

```text
main.py                  Punto de entrada
rey_sabanas/
  app.py                 Interfaz gráfica con Tkinter
  services.py            Reglas de ventas, productos, clientes e inventario
  db.py                  Conexión SQLite, esquema y autenticación
assets/
  logo_rey_sabanas.png   Logo de la pantalla principal
  welcome_background.png Bienvenida gráfica de la interfaz
data/
  rey_sabanas.db         Base local creada al iniciar
```

La interfaz llama a los servicios; estos aplican las reglas del negocio y guardan los cambios mediante la capa de base de datos. Las opciones de **Mantenimiento** y **Reportes** abren cada módulo en una ventana propia; al cerrar una ventana, se conserva abierta para volver a mostrarla desde el menú.

En **Reportes → Resumen del negocio** se muestran ventas del día y del mes, productos activos, alertas para productos con 5 unidades o menos y las últimas ocho ventas. El resumen se actualiza al registrar ventas, productos o entradas de inventario.

## Página web

Abre `web/index.html` en un navegador para ver la página de presentación de **TECNOLOGÍA PERÚ S.A.C.** Incluye catálogo de accesorios informáticos, fotos, filtros por categoría, formulario de contacto y metadatos SEO. Las imágenes y la tipografía se cargan desde Internet. Antes de publicar, reemplaza `TU-DOMINIO` en `web/robots.txt` y `web/sitemap.xml` por el dominio real, y actualiza el correo de contacto de demostración en `web/index.html` y `web/script.js`.

## Requisitos

- Windows, macOS o Linux con Python 3.10 o posterior.
- Tkinter disponible (viene incluido en la mayoría de instalaciones de Python).

## Inicio

Desde esta carpeta, ejecuta:

```bash
python main.py
```

Primer acceso:

- Usuario: `admin`
- Contraseña: `admin123`

Cambia la contraseña desde **Seguridad → Cambiar contraseña** después del primer acceso. La contraseña se guarda con derivación PBKDF2; la boleta es un comprobante interno y no equivale a una boleta electrónica validada por SUNAT.

## Copia de seguridad

Cierra la aplicación y copia `data/rey_sabanas.db` a un lugar seguro. La carpeta `data` se crea automáticamente al iniciar.

## Alcance de esta versión

Incluye inicio de sesión, catálogo de productos, clientes, ventas en una transacción, descuento de existencias, historial y movimientos de inventario, boletas internas y reportes diarios/mensuales. Funciona para un usuario en una computadora. No incluye facturación electrónica, sincronización en nube ni acceso simultáneo.
