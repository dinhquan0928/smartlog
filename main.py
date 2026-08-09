from flask import Flask, render_template, request, jsonify, send_file
import mysql.connector
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
import webbrowser
import folium
from folium import plugins
import heapq
import math
import json
import threading
from sklearn.ensemble import AdaBoostRegressor
import warnings
warnings.filterwarnings('ignore')

import os
from flask import Flask, render_template

# --- CÁCH FIX TRIỆT ĐỂ ---
# Lấy đường dẫn tuyệt đối của thư mục chứa file main.py
base_dir = os.path.abspath(os.path.dirname(__file__))

# Khởi tạo Flask và chỉ định chính xác đường dẫn thư mục templates
# Điều này giúp Flask luôn tìm đúng thư mục 'templates' nằm cạnh file main.py
# Bất kể bạn chạy file từ thư mục nào đi nữa.
app = Flask(__name__, template_folder=os.path.join(base_dir, 'templates'))

# --- CÁC ROUTE CỦA BẠN (Giữ nguyên) ---
@app.route('/')
def index():
    return render_template('index.html')

# --- KIỂM TRA ---
if __name__ == '__main__':
    # In ra đường dẫn Flask đang tìm để bạn tự kiểm tra
    print(">>> Flask dang tim template o thu muc:", app.jinja_loader.searchpath)
    print(">>> Neu file index.html khong nam o day, ban can di chuyen no vao day.")
    
    app.run(debug=True)

# ================= CẤU HÌNH KẾT NỐI =================
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '2809',
    'database': 'smart_logistics'
}

def connect_db():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except mysql.connector.Error as e:
        print(f"❌ Lỗi kết nối: {e}")
        return None

# ================= THUẬT TOÁN A* (A-STAR) =================
class AStarPathfinding:
    def __init__(self):
        self.grid_size = 100
        self.obstacles = self.init_obstacles()
    
    def init_obstacles(self):
        obstacles = set()
        # Sông Sài Gòn
        for i in range(30, 70):
            obstacles.add((i, 20))
            obstacles.add((i, 21))
        # Khu trung tâm Quận 1
        for i in range(45, 55):
            for j in range(45, 55):
                obstacles.add((i, j))
        return obstacles
    
    def haversine_distance(self, lat1, lon1, lat2, lon2):
        R = 6371
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)
        a = math.sin(delta_lat/2)**2 + math.cos(lat1_rad)*math.cos(lat2_rad)*math.sin(delta_lon/2)**2
        return R * 2 * math.asin(math.sqrt(a))
    
    def lat_lon_to_grid(self, lat, lon, lat_min=10.76, lat_max=10.80, lon_min=106.68, lon_max=106.72):
        grid_x = int((lat - lat_min) / (lat_max - lat_min) * self.grid_size)
        grid_y = int((lon - lon_min) / (lon_max - lon_min) * self.grid_size)
        return max(0, min(grid_x, self.grid_size-1)), max(0, min(grid_y, self.grid_size-1))
    
    def grid_to_lat_lon(self, grid_x, grid_y, lat_min=10.76, lat_max=10.80, lon_min=106.68, lon_max=106.72):
        lat = lat_min + (grid_x / self.grid_size) * (lat_max - lat_min)
        lon = lon_min + (grid_y / self.grid_size) * (lon_max - lon_min)
        return lat, lon
    
    def heuristic(self, a, b):
        return math.sqrt((a[0]-b[0])**2 + (a[1]-b[1])**2)
    
    def get_neighbors(self, node):
        neighbors = []
        for dx, dy in [(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)]:
            new_x, new_y = node[0]+dx, node[1]+dy
            if 0 <= new_x < self.grid_size and 0 <= new_y < self.grid_size:
                if (new_x, new_y) not in self.obstacles:
                    neighbors.append((new_x, new_y))
        return neighbors
    
    def find_path(self, start_lat, start_lon, end_lat, end_lon):
        start = self.lat_lon_to_grid(start_lat, start_lon)
        end = self.lat_lon_to_grid(end_lat, end_lon)
        
        open_set = [(0, start)]
        came_from = {}
        g_score = {start: 0}
        f_score = {start: self.heuristic(start, end)}
        
        while open_set:
            current = heapq.heappop(open_set)[1]
            if current == end:
                path = []
                while current in came_from:
                    path.append(current)
                    current = came_from[current]
                path.append(start)
                path.reverse()
                return path
            for neighbor in self.get_neighbors(current):
                move_cost = 1.4 if abs(neighbor[0]-current[0]) + abs(neighbor[1]-current[1]) == 2 else 1
                tentative_g = g_score[current] + move_cost
                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + self.heuristic(neighbor, end)
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))
        return None
    
    def get_route_coords(self, start_lat, start_lon, end_lat, end_lon):
        path = self.find_path(start_lat, start_lon, end_lat, end_lon)
        if path:
            return [self.grid_to_lat_lon(x, y) for x, y in path]
        return None

astar = AStarPathfinding()

# ================= THUẬT TOÁN ADABOOST =================
class AdaBoostPredictor:
    def __init__(self):
        self.model = None
        self.is_trained = False
    
    def train(self, conn):
        try:
            df = pd.read_sql("""
                SELECT distance_km, traffic_level, time_of_day, 
                       number_of_stops, actual_delivery_minutes 
                FROM historical_records
            """, conn)
            
            if len(df) < 10:
                print("⚠️ Không đủ dữ liệu để train AdaBoost (cần ít nhất 10 mẫu)")
                return False
            
            features = ['distance_km', 'traffic_level', 'time_of_day', 'number_of_stops']
            X = df[features]
            y = df['actual_delivery_minutes']
            
            self.model = AdaBoostRegressor(n_estimators=50, learning_rate=1.0, random_state=42)
            self.model.fit(X, y)
            self.is_trained = True
            print(f"✅ Đã train AdaBoost thành công với {len(df)} mẫu dữ liệu lịch sử")
            return True
        except Exception as e:
            print(f"❌ Lỗi train AdaBoost: {e}")
            return False
    
    def predict(self, distance_km, traffic_level, time_of_day, number_of_stops):
        if not self.is_trained or self.model is None:
            base_time = distance_km * 6
            traffic_factor = traffic_level * 3
            stops_factor = number_of_stops * 2
            return base_time + traffic_factor + stops_factor + 10
        
        X_pred = pd.DataFrame([{
            'distance_km': distance_km,
            'traffic_level': traffic_level,
            'time_of_day': time_of_day,
            'number_of_stops': number_of_stops
        }])
        prediction = self.model.predict(X_pred)[0]
        return max(prediction, 5)

adaboost = AdaBoostPredictor()

# ================= API ROUTES =================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/statistics')
def api_statistics():
    conn = connect_db()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    try:
        orders = pd.read_sql("SELECT * FROM orders", conn)
        shippers = pd.read_sql("SELECT * FROM shipper", conn)
        warehouses = pd.read_sql("SELECT * FROM warehouse", conn)
        history = pd.read_sql("SELECT * FROM historical_records", conn)
        
        stats = {
            'total_orders': len(orders),
            'total_weight': float(orders['weight_kg'].sum()) if not orders.empty else 0,
            'total_value': float(orders['order_value'].sum()) if not orders.empty else 0,
            'total_shippers': len(shippers),
            'online_shippers': int((shippers['status'] == 'online').sum()) if not shippers.empty else 0,
            'total_warehouses': len(warehouses),
            'active_warehouses': int((warehouses['status'] == 'active').sum()) if not warehouses.empty else 0,
            'avg_delivery_time': float(history['actual_delivery_minutes'].mean()) if not history.empty else 0,
            'delay_rate': float((history['delay_minutes'] > 0).mean() * 100) if not history.empty else 0
        }
        
        if not orders.empty:
            stats['priority_stats'] = {int(k): int(v) for k, v in orders.groupby('priority').size().to_dict().items()}
            hist, bins = np.histogram(orders['weight_kg'], bins=8, range=(0, 25))
            stats['weight_distribution'] = [int(x) for x in hist]
        else:
            stats['priority_stats'] = {1: 0, 2: 0, 3: 0}
            stats['weight_distribution'] = [0] * 8
        
        return jsonify(stats)
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

@app.route('/api/orders')
def api_orders():
    conn = connect_db()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    try:
        df = pd.read_sql("SELECT order_id, latitude, longitude, weight_kg, priority, order_value, address_text FROM orders", conn)
        return jsonify(df.to_dict('records'))
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

@app.route('/api/warehouses')
def api_warehouses():
    conn = connect_db()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    try:
        df = pd.read_sql("SELECT warehouse_id, latitude, longitude, warehouse_type, status FROM warehouse", conn)
        return jsonify(df.to_dict('records'))
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

@app.route('/api/shippers')
def api_shippers():
    conn = connect_db()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    try:
        df = pd.read_sql("SELECT shipper_id, name, latitude, longitude, vehicle_type, rating, status FROM shipper", conn)
        return jsonify(df.to_dict('records'))
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

@app.route('/api/history')
def api_history():
    conn = connect_db()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    try:
        query = """
        SELECT h.*, s.name as shipper_name 
        FROM historical_records h
        LEFT JOIN shipper s ON h.shipper_id = s.shipper_id
        ORDER BY h.record_id
        """
        df = pd.read_sql(query, conn)
        return jsonify(df.to_dict('records'))
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

@app.route('/api/route')
def api_route():
    try:
        start_lat = float(request.args.get('start_lat', 10.7769))
        start_lon = float(request.args.get('start_lon', 106.7009))
        end_lat = float(request.args.get('end_lat', 10.7800))
        end_lon = float(request.args.get('end_lon', 106.6950))
        
        straight_distance = astar.haversine_distance(start_lat, start_lon, end_lat, end_lon)
        route_coords = astar.get_route_coords(start_lat, start_lon, end_lat, end_lon)
        
        if route_coords:
            route_distance = 0
            for i in range(len(route_coords) - 1):
                route_distance += astar.haversine_distance(
                    route_coords[i][0], route_coords[i][1],
                    route_coords[i+1][0], route_coords[i+1][1]
                )
        else:
            route_coords = [[start_lat, start_lon], [end_lat, end_lon]]
            route_distance = straight_distance
        
        saving = round((1 - route_distance/straight_distance) * 100, 1) if straight_distance > 0 else 0
        
        return jsonify({
            'start': [start_lat, start_lon],
            'end': [end_lat, end_lon],
            'straight_distance': round(straight_distance, 3),
            'route_distance': round(route_distance, 3),
            'saving_percent': saving,
            'route_coords': route_coords
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/predict')
def api_predict():
    try:
        distance = float(request.args.get('distance', 5))
        traffic = int(request.args.get('traffic', 2))
        hour = int(request.args.get('hour', 12))
        stops = int(request.args.get('stops', 3))
        
        predicted_time = adaboost.predict(distance, traffic, hour, stops)
        
        warnings_list = []
        if traffic >= 3:
            warnings_list.append("🚦 Giao thông cao, nên đi sớm hơn!")
        if stops >= 5:
            warnings_list.append("🛑 Nhiều điểm dừng, có thể bị trễ!")
        if hour in [7, 8, 17, 18, 19]:
            warnings_list.append("⏰ Giờ cao điểm, dễ bị kẹt xe!")
        
        return jsonify({
            'predicted_minutes': round(predicted_time, 0),
            'predicted_hours': round(predicted_time / 60, 1),
            'confidence': 85 if adaboost.is_trained else 60,
            'warnings': warnings_list
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/add_order', methods=['POST'])
def api_add_order():
    data = request.json
    conn = connect_db()
    if not conn:
        return jsonify({'success': False, 'error': 'Database connection failed'}), 500
    
    cursor = conn.cursor()
    try:
        order_id = data.get('order_id', '').upper()
        cursor.execute("SELECT order_id FROM orders WHERE order_id = %s", (order_id,))
        if cursor.fetchone():
            return jsonify({'success': False, 'error': 'Mã đơn hàng đã tồn tại!'})
        
        cursor.execute("""
            INSERT INTO orders 
            (order_id, latitude, longitude, placed_at, weight_kg, priority, 
             delivery_deadline, zone_id, address_text, order_value, Note)
            VALUES (%s, %s, %s, NOW(), %s, %s, NOW() + INTERVAL 8 HOUR, 1, %s, %s, %s)
        """, (order_id, data['latitude'], data['longitude'], data['weight_kg'], 
              data['priority'], data['address_text'], data['order_value'], data.get('note', '')))
        
        conn.commit()
        return jsonify({'success': True, 'message': f'Đã thêm đơn hàng {order_id}'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})
    finally:
        cursor.close()
        conn.close()

@app.route('/api/delete_order/<order_id>', methods=['DELETE'])
def api_delete_order(order_id):
    conn = connect_db()
    if not conn:
        return jsonify({'success': False, 'error': 'Database connection failed'}), 500
    
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM orders WHERE order_id = %s", (order_id,))
        conn.commit()
        if cursor.rowcount > 0:
            return jsonify({'success': True, 'message': f'Đã xóa đơn hàng {order_id}'})
        else:
            return jsonify({'success': False, 'error': 'Không tìm thấy đơn hàng!'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})
    finally:
        cursor.close()
        conn.close()

@app.route('/api/map')
def generate_map():
    conn = connect_db()
    if not conn:
        return jsonify({'error': 'Database connection failed'}), 500
    
    try:
        orders = pd.read_sql("SELECT order_id, latitude, longitude, weight_kg, priority, order_value, address_text FROM orders", conn)
        warehouses = pd.read_sql("SELECT warehouse_id, latitude, longitude, warehouse_type, status FROM warehouse", conn)
        shippers = pd.read_sql("SELECT shipper_id, name, latitude, longitude, vehicle_type, rating, status FROM shipper", conn)
        
        if orders.empty:
            return jsonify({'error': 'Không có dữ liệu đơn hàng'}), 404
        
        center_lat, center_lon = 10.7769, 106.7009
        m = folium.Map(location=[center_lat, center_lon], zoom_start=14, control_scale=True)
        folium.TileLayer('OpenStreetMap', name='Đường phố').add_to(m)
        
        # Vẽ kho
        for _, row in warehouses.iterrows():
            color = 'lightblue' if row['warehouse_type'] == 'cold' else 'orange'
            icon_name = 'snowflake' if row['warehouse_type'] == 'cold' else 'home'
            folium.Marker(
                [row['latitude'], row['longitude']],
                popup=f"🏭 {row['warehouse_id']}<br>{row['warehouse_type']}",
                icon=folium.Icon(color=color, icon=icon_name, prefix='fa')
            ).add_to(m)
        
        # Vẽ shipper
        for _, row in shippers.iterrows():
            color = 'green' if row['status'] == 'online' else ('orange' if row['status'] == 'busy' else 'gray')
            folium.Marker(
                [row['latitude'], row['longitude']],
                popup=f"🛵 {row['name']}<br>⭐{row['rating']}",
                icon=folium.Icon(color=color, icon='motorcycle', prefix='fa')
            ).add_to(m)
        
        # Vẽ đơn hàng
        priority_colors = {1: 'darkred', 2: 'orange', 3: 'green'}
        for _, row in orders.iterrows():
            folium.CircleMarker(
                [row['latitude'], row['longitude']],
                radius=8,
                popup=f"<b>{row['order_id']}</b><br>{row['address_text'][:50]}<br>{row['weight_kg']}kg",
                color=priority_colors.get(row['priority'], 'blue'),
                fill=True,
                fill_opacity=0.7,
                weight=2
            ).add_to(m)
        
        # Heatmap
        heat_data = [[row['latitude'], row['longitude']] for _, row in orders.iterrows()]
        plugins.HeatMap(heat_data, radius=15, blur=10, min_opacity=0.3).add_to(m)
        
        # Lưu file
        map_file = os.path.join(os.path.dirname(__file__), 'static', 'smart_logistics_map.html')
        os.makedirs(os.path.dirname(map_file), exist_ok=True)
        m.save(map_file)
        
        return jsonify({'map_url': '/static/smart_logistics_map.html'})
        
    except Exception as e:
        print(f"❌ Lỗi tạo bản đồ: {str(e)}")
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

# ================= KHỞI TẠO VÀ CHẠY APP =================
def init_system():
    """Khởi tạo hệ thống, train model"""
    print("=" * 60)
    print("🚀 KHỞI TẠO HỆ THỐNG SMART LOGISTICS")
    print("=" * 60)
    print("📌 Thuật toán sử dụng: A* (tìm đường) + AdaBoost (dự đoán)")
    print("-" * 60)
    
    conn = connect_db()
    if conn:
        print("✅ Kết nối database thành công!")
        adaboost.train(conn)
        conn.close()
    else:
        print("❌ Không thể kết nối database!")
        print("💡 Kiểm tra lại: host, user, password, database name")

def open_browser():
    webbrowser.open('http://127.0.0.1:5000')

if __name__ == '__main__':
    init_system()
    print("\n" + "=" * 60)
    print("🌐 Mở trình duyệt tại: http://127.0.0.1:5000")
    print("=" * 60)
    threading.Timer(1.5, open_browser).start()
    app.run(debug=True, port=5000)