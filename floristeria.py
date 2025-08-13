#!/usr/bin/env python3
"""
Sistema de Inventario para Floristería Dudi Dudy
Aplicación web desarrollada con Python puro (sin dependencias externas)
"""

import http.server
import socketserver
import json
import urllib.parse
from datetime import datetime, timedelta
import webbrowser
import threading
import time

# Puerto del servidor
PORT = 8080

# Base de datos en memoria
productos = [
    {
        'id': 1,
        'nombre': 'Rosas Rojas',
        'categoria': 'flores-frescas',
        'precio': 25.00,
        'stock': 15,
        'stock_minimo': 10,
        'fecha_vencimiento': '2024-06-01',
        'descripcion': 'Rosas rojas frescas importadas',
        'fecha_creacion': datetime.now().isoformat()
    },
    {
        'id': 2,
        'nombre': 'Orquídeas Blancas',
        'categoria': 'plantas',
        'precio': 45.00,
        'stock': 5,
        'stock_minimo': 8,
        'fecha_vencimiento': None,
        'descripcion': 'Orquídeas en maceta',
        'fecha_creacion': datetime.now().isoformat()
    },
    {
        'id': 3,
        'nombre': 'Girasoles',
        'categoria': 'flores-frescas',
        'precio': 18.00,
        'stock': 20,
        'stock_minimo': 15,
        'fecha_vencimiento': '2024-05-25',
        'descripcion': 'Girasoles frescos del campo',
        'fecha_creacion': datetime.now().isoformat()
    }
]

categorias = {
    'flores-frescas': 'Flores Frescas',
    'plantas': 'Plantas',
    'arreglos': 'Arreglos Florales',
    'accesorios': 'Accesorios',
    'semillas': 'Semillas',
    'macetas': 'Macetas'
}

def obtener_siguiente_id():
    """Obtiene el siguiente ID disponible para un producto"""
    if not productos:
        return 1
    return max(p['id'] for p in productos) + 1

def calcular_estadisticas():
    """Calcula estadísticas del inventario"""
    total_productos = len(productos)
    stock_bajo = sum(1 for p in productos if p['stock'] <= p['stock_minimo'])
    valor_total = sum(p['precio'] * p['stock'] for p in productos)
    
    return {
        'total_productos': total_productos,
        'stock_bajo': stock_bajo,
        'valor_total': valor_total
    }

def obtener_alertas():
    """Obtiene alertas de stock bajo y productos por vencer"""
    alertas = []
    hoy = datetime.now().date()
    
    # Alertas de stock bajo
    for producto in productos:
        if producto['stock'] <= producto['stock_minimo']:
            alertas.append({
                'tipo': 'warning',
                'mensaje': f"⚠️ Stock bajo: {producto['nombre']} ({producto['stock']} unidades disponibles)"
            })
    
    # Alertas de productos por vencer
    for producto in productos:
        if producto['fecha_vencimiento']:
            try:
                fecha_vencimiento = datetime.strptime(producto['fecha_vencimiento'], '%Y-%m-%d').date()
                dias_restantes = (fecha_vencimiento - hoy).days
                
                if dias_restantes < 0:
                    alertas.append({
                        'tipo': 'danger',
                        'mensaje': f"🚨 Vencido: {producto['nombre']} - Revisar inmediatamente"
                    })
                elif dias_restantes <= 7:
                    alertas.append({
                        'tipo': 'warning',
                        'mensaje': f"⏰ Por vencer: {producto['nombre']} ({dias_restantes} días restantes)"
                    })
            except:
                pass
    
    return alertas

def formatear_fecha(fecha_str):
    """Formatea fecha para mostrar en la interfaz"""
    if not fecha_str:
        return 'Sin fecha'
    try:
        fecha = datetime.strptime(fecha_str, '%Y-%m-%d')
        return fecha.strftime('%d/%m/%Y')
    except:
        return fecha_str

def generar_html_base(contenido, titulo="Inventario", tab_activa="inventory"):
    """Genera el HTML base de la aplicación"""
    stats = calcular_estadisticas()
    
    return f"""
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{titulo} - Floristería Dudi Dudy</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 10px;
        }}

        .container {{
            max-width: 500px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.1);
            overflow: hidden;
        }}

        .header {{
            background: linear-gradient(135deg, #ff6b6b, #feca57);
            color: white;
            padding: 20px;
            text-align: center;
        }}

        .header h1 {{
            font-size: 24px;
            margin-bottom: 10px;
        }}

        .stats {{
            display: flex;
            justify-content: space-around;
            margin-top: 15px;
        }}

        .stat-card {{
            background: rgba(255,255,255,0.2);
            padding: 10px;
            border-radius: 10px;
            text-align: center;
            flex: 1;
            margin: 0 5px;
        }}

        .stat-number {{
            font-size: 20px;
            font-weight: bold;
        }}

        .stat-label {{
            font-size: 12px;
            opacity: 0.9;
        }}

        .nav-tabs {{
            display: flex;
            background: #f8f9fa;
        }}

        .nav-tab {{
            flex: 1;
            padding: 15px 10px;
            text-align: center;
            background: none;
            border: none;
            cursor: pointer;
            font-size: 14px;
            transition: all 0.3s;
            text-decoration: none;
            color: #666;
        }}

        .nav-tab.active {{
            background: white;
            color: #667eea;
            font-weight: bold;
            border-bottom: 3px solid #667eea;
        }}

        .tab-content {{
            padding: 20px;
            min-height: 400px;
        }}

        .form-group {{
            margin-bottom: 15px;
        }}

        .form-group label {{
            display: block;
            margin-bottom: 5px;
            font-weight: 500;
            color: #333;
        }}

        .form-group input,
        .form-group textarea,
        .form-group select {{
            width: 100%;
            padding: 12px;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            font-size: 16px;
            transition: border-color 0.3s;
        }}

        .form-group input:focus,
        .form-group textarea:focus,
        .form-group select:focus {{
            outline: none;
            border-color: #667eea;
        }}

        .btn {{
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            padding: 12px 25px;
            border: none;
            border-radius: 25px;
            cursor: pointer;
            font-size: 16px;
            font-weight: bold;
            transition: all 0.3s;
            text-decoration: none;
            display: inline-block;
            text-align: center;
        }}

        .btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(102, 126, 234, 0.3);
        }}

        .btn-danger {{
            background: linear-gradient(135deg, #ff6b6b, #ee5a52);
        }}

        .btn-small {{
            padding: 8px 15px;
            font-size: 14px;
            margin: 5px;
        }}

        .btn-full {{
            width: 100%;
            margin-top: 10px;
        }}

        .product-card {{
            background: #f8f9fa;
            border-radius: 15px;
            padding: 15px;
            margin-bottom: 15px;
            border-left: 5px solid #667eea;
            transition: all 0.3s;
        }}

        .product-card:hover {{
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(0,0,0,0.1);
        }}

        .product-card.low-stock {{
            border-left-color: #feca57;
            background: #fff9e6;
        }}

        .product-card.expired {{
            border-left-color: #ff6b6b;
            background: #ffe6e6;
        }}

        .product-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
        }}

        .product-name {{
            font-weight: bold;
            font-size: 18px;
            color: #333;
        }}

        .product-price {{
            font-size: 16px;
            font-weight: bold;
            color: #27ae60;
        }}

        .product-details {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px;
            margin-bottom: 10px;
        }}

        .product-detail {{
            font-size: 14px;
            color: #666;
        }}

        .product-actions {{
            display: flex;
            gap: 10px;
            margin-top: 10px;
        }}

        .alert {{
            background: #ff6b6b;
            color: white;
            padding: 15px;
            border-radius: 10px;
            margin-bottom: 15px;
            animation: pulse 2s infinite;
        }}

        .alert.warning {{
            background: #feca57;
            color: #333;
        }}

        .alert.success {{
            background: #27ae60;
            color: white;
        }}

        @keyframes pulse {{
            0% {{ opacity: 1; }}
            50% {{ opacity: 0.7; }}
            100% {{ opacity: 1; }}
        }}

        .empty-state {{
            text-align: center;
            padding: 40px 20px;
            color: #666;
        }}

        .empty-state .icon {{
            font-size: 64px;
            margin-bottom: 20px;
        }}

        @media (max-width: 480px) {{
            .container {{
                margin: 0;
                border-radius: 0;
                min-height: 100vh;
            }}
            
            .header {{
                border-radius: 0;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🌸 Floristería Dudi Dudy</h1>
            <p>Sistema de Inventario</p>
            <div class="stats">
                <div class="stat-card">
                    <div class="stat-number">{stats['total_productos']}</div>
                    <div class="stat-label">Productos</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">{stats['stock_bajo']}</div>
                    <div class="stat-label">Stock Bajo</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">${stats['valor_total']:.2f}</div>
                    <div class="stat-label">Valor Total</div>
                </div>
            </div>
        </div>

        <div class="nav-tabs">
            <a href="/" class="nav-tab {'active' if tab_activa == 'inventory' else ''}">📦 Inventario</a>
            <a href="/agregar" class="nav-tab {'active' if tab_activa == 'add' else ''}">➕ Agregar</a>
            <a href="/alertas" class="nav-tab {'active' if tab_activa == 'alerts' else ''}">⚠️ Alertas</a>
        </div>

        <div class="tab-content">
            {contenido}
        </div>
    </div>
</body>
</html>
"""

def generar_pagina_inventario():
    """Genera la página de inventario"""
    if not productos:
        contenido = '''
            <div class="empty-state">
                <div class="icon">🌸</div>
                <h3>No hay productos</h3>
                <p>Agrega tu primer producto para comenzar</p>
                <a href="/agregar" class="btn" style="margin-top: 20px;">Agregar Producto</a>
            </div>
        '''
    else:
        productos_html = ""
        for producto in productos:
            clase_card = "product-card"
            if producto['stock'] <= producto['stock_minimo']:
                clase_card += " low-stock"
            
            if producto['fecha_vencimiento']:
                try:
                    fecha_venc = datetime.strptime(producto['fecha_vencimiento'], '%Y-%m-%d').date()
                    if fecha_venc < datetime.now().date():
                        clase_card += " expired"
                except:
                    pass
            
            productos_html += f'''
                <div class="{clase_card}">
                    <div class="product-header">
                        <div class="product-name">{producto['nombre']}</div>
                        <div class="product-price">${producto['precio']:.2f}</div>
                    </div>
                    <div class="product-details">
                        <div class="product-detail">
                            <strong>Categoría:</strong> {categorias.get(producto['categoria'], producto['categoria'])}
                        </div>
                        <div class="product-detail">
                            <strong>Stock:</strong> {producto['stock']} unidades
                        </div>
                        <div class="product-detail">
                            <strong>Stock Mínimo:</strong> {producto['stock_minimo']}
                        </div>
                        <div class="product-detail">
                            <strong>Vence:</strong> {formatear_fecha(producto['fecha_vencimiento'])}
                        </div>
                    </div>
                    {f'<p style="color: #666; font-size: 14px; margin: 10px 0;">{producto["descripcion"]}</p>' if producto.get('descripcion') else ''}
                    <div class="product-actions">
                        <a href="/editar?id={producto['id']}" class="btn btn-small">✏️ Editar</a>
                        <a href="/eliminar?id={producto['id']}" 
                           class="btn btn-danger btn-small"
                           onclick="return confirm('¿Estás segura de que quieres eliminar este producto?')">🗑️ Eliminar</a>
                    </div>
                </div>
            '''
        contenido = productos_html
    
    return generar_html_base(contenido, "Inventario", "inventory")

def generar_pagina_agregar():
    """Genera la página para agregar productos"""
    opciones_categoria = ""
    for key, value in categorias.items():
        opciones_categoria += f'<option value="{key}">{value}</option>'
    
    contenido = f'''
        <form method="POST" action="/agregar">
            <div class="form-group">
                <label>Nombre del Producto</label>
                <input type="text" name="nombre" required>
            </div>
            
            <div class="form-group">
                <label>Categoría</label>
                <select name="categoria" required>
                    <option value="">Seleccionar categoría</option>
                    {opciones_categoria}
                </select>
            </div>

            <div class="form-group">
                <label>Precio Unitario ($)</label>
                <input type="number" name="precio" step="0.01" required>
            </div>

            <div class="form-group">
                <label>Cantidad en Stock</label>
                <input type="number" name="stock" required>
            </div>

            <div class="form-group">
                <label>Stock Mínimo</label>
                <input type="number" name="stock_minimo" required>
            </div>

            <div class="form-group">
                <label>Fecha de Caducidad</label>
                <input type="date" name="fecha_vencimiento">
            </div>

            <div class="form-group">
                <label>Descripción</label>
                <textarea name="descripcion" rows="3"></textarea>
            </div>

            <button type="submit" class="btn btn-full">Agregar Producto</button>
        </form>
    '''
    
    return generar_html_base(contenido, "Agregar Producto", "add")

def generar_pagina_alertas():
    """Genera la página de alertas"""
    alertas = obtener_alertas()
    
    if not alertas:
        contenido = '''
            <div class="empty-state">
                <div class="icon">✅</div>
                <h3>¡Todo en orden!</h3>
                <p>No hay alertas pendientes</p>
            </div>
        '''
    else:
        alertas_html = ""
        for alerta in alertas:
            clase_alerta = "alert warning" if alerta['tipo'] == 'warning' else "alert"
            alertas_html += f'<div class="{clase_alerta}">{alerta["mensaje"]}</div>'
        contenido = alertas_html
    
    return generar_html_base(contenido, "Alertas", "alerts")

class FloristeriHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        """Maneja las peticiones GET"""
        path = self.path.split('?')[0]  # Remover parámetros de consulta
        
        # Página principal - Inventario
        if path == '/' or path == '/index':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(generar_pagina_inventario().encode('utf-8'))
        
        # Página agregar producto
        elif path == '/agregar':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(generar_pagina_agregar().encode('utf-8'))
        
        # Página de alertas
        elif path == '/alertas':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(generar_pagina_alertas().encode('utf-8'))
        
        # Eliminar producto
        elif path == '/eliminar':
            query = urllib.parse.urlparse(self.path).query
            params = urllib.parse.parse_qs(query)
            if 'id' in params:
                try:
                    id_eliminar = int(params['id'][0])
                    global productos
                    productos = [p for p in productos if p['id'] != id_eliminar]
                    print(f"✅ Producto eliminado: ID {id_eliminar}")
                except:
                    pass
            
            # Redirigir a inventario
            self.send_response(302)
            self.send_header('Location', '/')
            self.end_headers()
        
        # Editar producto
        elif path == '/editar':
            query = urllib.parse.urlparse(self.path).query
            params = urllib.parse.parse_qs(query)
            if 'id' in params:
                try:
                    id_editar = int(params['id'][0])
                    producto = next((p for p in productos if p['id'] == id_editar), None)
                    if producto:
                        contenido = self.generar_formulario_edicion(producto)
                        self.send_response(200)
                        self.send_header('Content-type', 'text/html; charset=utf-8')
                        self.end_headers()
                        self.wfile.write(generar_html_base(contenido, "Editar Producto", "edit").encode('utf-8'))
                        return
                except:
                    pass
            
            # Si no se encuentra el producto, redirigir
            self.send_response(302)
            self.send_header('Location', '/')
            self.end_headers()
        
        # API endpoints
        elif path == '/api/stats':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(calcular_estadisticas()).encode('utf-8'))
        
        elif path == '/api/alertas':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(obtener_alertas()).encode('utf-8'))
        
        else:
            # Página no encontrada
            self.send_response(404)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(b'<h1>404 - Pagina no encontrada</h1>')
    
    def do_POST(self):
        """Maneja las peticiones POST"""
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length).decode('utf-8')
        form_data = urllib.parse.parse_qs(post_data)
        
        # Procesar formulario de agregar producto
        if self.path == '/agregar':
            try:
                nuevo_producto = {
                    'id': obtener_siguiente_id(),
                    'nombre': form_data['nombre'][0],
                    'categoria': form_data['categoria'][0],
                    'precio': float(form_data['precio'][0]),
                    'stock': int(form_data['stock'][0]),
                    'stock_minimo': int(form_data['stock_minimo'][0]),
                    'fecha_vencimiento': form_data['fecha_vencimiento'][0] if form_data['fecha_vencimiento'][0] else None,
                    'descripcion': form_data['descripcion'][0] if 'descripcion' in form_data else '',
                    'fecha_creacion': datetime.now().isoformat()
                }
                
                productos.append(nuevo_producto)
                print(f"✅ Producto agregado: {nuevo_producto['nombre']}")
                
                # Redirigir al inventario
                self.send_response(302)
                self.send_header('Location', '/')
                self.end_headers()
                
            except Exception as e:
                print(f"❌ Error al agregar producto: {e}")
                self.send_response(400)
                self.end_headers()
        
        # Procesar formulario de editar producto
        elif self.path.startswith('/editar'):
            try:
                query = urllib.parse.urlparse(self.path).query
                params = urllib.parse.parse_qs(query)
                if 'id' in params:
                    id_editar = int(params['id'][0])
                    producto = next((p for p in productos if p['id'] == id_editar), None)
                    if producto:
                        producto['nombre'] = form_data['nombre'][0]
                        producto['categoria'] = form_data['categoria'][0]
                        producto['precio'] = float(form_data['precio'][0])
                        producto['stock'] = int(form_data['stock'][0])
                        producto['stock_minimo'] = int(form_data['stock_minimo'][0])
                        producto['fecha_vencimiento'] = form_data['fecha_vencimiento'][0] if form_data['fecha_vencimiento'][0] else None
                        producto['descripcion'] = form_data['descripcion'][0] if 'descripcion' in form_data else ''
                        
                        print(f"✅ Producto actualizado: {producto['nombre']}")
                
                # Redirigir al inventario
                self.send_response(302)
                self.send_header('Location', '/')
                self.end_headers()
                
            except Exception as e:
                print(f"❌ Error al actualizar producto: {e}")
                self.send_response(400)
                self.end_headers()
    
    def generar_formulario_edicion(self, producto):
        """Genera el formulario de edición de producto"""
        opciones_categoria = ""
        for key, value in categorias.items():
            selected = 'selected' if key == producto['categoria'] else ''
            opciones_categoria += f'<option value="{key}" {selected}>{value}</option>'
        
        return f'''
            <h3>Editar Producto</h3>
            <form method="POST" action="/editar?id={producto['id']}">
                <div class="form-group">
                    <label>Nombre del Producto</label>
                    <input type="text" name="nombre" value="{producto['nombre']}" required>
                </div>
                
                <div class="form-group">
                    <label>Categoría</label>
                    <select name="categoria" required>
                        {opciones_categoria}
                    </select>
                </div>

                <div class="form-group">
                    <label>Precio Unitario ($)</label>
                    <input type="number" name="precio" step="0.01" value="{producto['precio']}" required>
                </div>

                <div class="form-group">
                    <label>Cantidad en Stock</label>
                    <input type="number" name="stock" value="{producto['stock']}" required>
                </div>

                <div class="form-group">
                    <label>Stock Mínimo</label>
                    <input type="number" name="stock_minimo" value="{producto['stock_minimo']}" required>
                </div>

                <div class="form-group">
                    <label>Fecha de Caducidad</label>
                    <input type="date" name="fecha_vencimiento" value="{producto['fecha_vencimiento'] or ''}">
                </div>

                <div class="form-group">
                    <label>Descripción</label>
                    <textarea name="descripcion" rows="3">{producto.get('descripcion', '')}</textarea>
                </div>

                <button type="submit" class="btn btn-full">Actualizar Producto</button>
                <a href="/" class="btn btn-full" style="background: #6c757d; margin-top: 10px;">Cancelar</a>
            </form>
        '''

def abrir_navegador():
    """Abre el navegador automáticamente"""
    time.sleep(2)  # Esperar a que el servidor inicie
    webbrowser.open(f'http://localhost:{PORT}')

if __name__ == '__main__':
    print("🌸 Iniciando Sistema de Inventario - Floristería Dudi Dudy")
    print("📱 Optimizado para dispositivos móviles")
    print("🐍 Versión Python puro (sin dependencias)")
    print(f"🔗 Accede desde: http://localhost:{PORT}")
    print("=" * 60)
    
    # Abrir navegador automáticamente
    threading.Thread(target=abrir_navegador, daemon=True).start()
    
    # Iniciar servidor
    with socketserver.TCPServer(("", PORT), FloristeriHandler) as httpd:
        print(f"🚀 Servidor iniciado en puerto {PORT}")
        print("📲 Para acceder desde tu celular usa la IP de tu PC")
        print("❌ Presiona Ctrl+C para detener el servidor")
        print("=" * 60)
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n🛑 Servidor detenido por el usuario")
            print("👋 ¡Gracias por usar el Sistema de Inventario Dudi Dudy!")