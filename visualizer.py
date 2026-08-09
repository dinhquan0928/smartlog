import mysql.connector
import matplotlib.pyplot as plt
import folium
from folium import plugins
import pandas as pd
import numpy as np
import webbrowser
import os
import heapq
import math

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

# ================= THUẬT TOÁN A* =================
class AStarPathfinding:
    def __init__(self):
        self.grid_size = 100
        self.obstacles = self.init_obstacles()
    
    def init_obstacles(self):
        obstacles = set()
        for i in range(30, 70):
            obstacles.add((i, 20))
            obstacles.add((i, 21))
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

astar = AStarPathfinding()

# ================= LẤY DỮ LIỆU =================
def get_orders():
    conn = connect_db()
    df = pd.read_sql("SELECT order_id, latitude, longitude, weight_kg, priority, order_value, address_text FROM orders", conn)
    conn.close()
    return df

def get_warehouses():
    conn = connect_db()
    df = pd.read_sql("SELECT warehouse_id, latitude, longitude, warehouse_type, status FROM warehouse", conn)
    conn.close()
    return df

def get_shippers():
    conn = connect_db()
    df = pd.read_sql("SELECT shipper_id, name, latitude, longitude, vehicle_type, rating, status FROM shipper", conn)
    conn.close()
    return df

def get_history():
    conn = connect_db()
    df = pd.read_sql("SELECT * FROM historical_records", conn)
    conn.close()
    return df

# ================= VẼ BIỂU ĐỒ =================
def plot_statistics():
    orders = get_orders()
    shippers = get_shippers()
    history = get_history()
    
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle('📊 THỐNG KÊ HỆ THỐNG SMART LOGISTICS', fontsize=16, fontweight='bold')
    
    # 1. Đơn hàng theo độ ưu tiên
    priority_counts = orders['priority'].value_counts().sort_index()
    colors = ['darkred', 'orange', 'green']
    axes[0,0].bar(priority_counts.index, priority_counts.values, color=colors)
    axes[0,0].set_xlabel('Độ ưu tiên')
    axes[0,0].set_ylabel('Số lượng')
    axes[0,0].set_title('Đơn hàng theo độ ưu tiên')
    for i, v in enumerate(priority_counts.values):
        axes[0,0].text(i+1, v+0.5, str(v), ha='center')
    
    # 2. Phân bố khối lượng
    axes[0,1].hist(orders['weight_kg'], bins=15, color='skyblue', edgecolor='black')
    axes[0,1].set_xlabel('Khối lượng (kg)')
    axes[0,1].set_ylabel('Số lượng')
    axes[0,1].set_title('Phân bố khối lượng đơn hàng')
    axes[0,1].axvline(orders['weight_kg'].mean(), color='red', linestyle='--', label=f'TB: {orders["weight_kg"].mean():.1f}kg')
    axes[0,1].legend()
    
    # 3. Rating Shipper
    axes[1,0].hist(shippers['rating'], bins=10, color='gold', edgecolor='black', alpha=0.7)
    axes[1,0].set_xlabel('Rating')
    axes[1,0].set_ylabel('Số lượng')
    axes[1,0].set_title('Phân bố rating Shipper')
    axes[1,0].axvline(shippers['rating'].mean(), color='red', linestyle='--', label=f'TB: {shippers["rating"].mean():.2f}')
    axes[1,0].legend()
    
    # 4. Thời gian giao hàng
    axes[1,1].hist(history['actual_delivery_minutes'], bins=15, color='lightcoral', edgecolor='black')
    axes[1,1].set_xlabel('Thời gian giao (phút)')
    axes[1,1].set_ylabel('Số lượng')
    axes[1,1].set_title('Phân bố thời gian giao hàng')
    axes[1,1].axvline(history['actual_delivery_minutes'].mean(), color='red', linestyle='--', label=f'TB: {history["actual_delivery_minutes"].mean():.1f} phút')
    axes[1,1].legend()
    
    plt.tight_layout()
    plt.savefig('statistics.png', dpi=300, bbox_inches='tight')
    plt.show()
    print("✅ Đã lưu biểu đồ: statistics.png")

# ================= VẼ BẢN ĐỒ =================
def create_map():
    orders = get_orders()
    warehouses = get_warehouses()
    shippers = get_shippers()
    
    center_lat, center_lon = 10.7769, 106.7009
    m = folium.Map(location=[center_lat, center_lon], zoom_start=14.5, control_scale=True)
    
    folium.TileLayer('OpenStreetMap', name='Đường phố').add_to(m)
    
    # Legend
    legend_html = '''
    <div style="position: fixed; bottom: 50px; right: 50px; background: white; padding: 10px; border-radius: 8px; border: 2px solid #444; font-size: 12px;">
        <b>📌 CHÚ THÍCH</b><br>
        <span style="color: darkred;">●</span> Đơn ưu tiên 1<br>
        <span style="color: orange;">●</span> Đơn ưu tiên 2<br>
        <span style="color: green;">●</span> Đơn ưu tiên 3<br>
        <span style="color: blue;">➖</span> Đường đi A*<br>
        <span style="background: rgba(255,0,0,0.3);">🔥</span> Khu vực nóng
    </div>
    '''
    
    # Vẽ kho
    for _, row in warehouses.iterrows():
        color = 'lightblue' if row['warehouse_type'] == 'cold' else 'orange'
        icon_name = 'snowflake' if row['warehouse_type'] == 'cold' else 'warehouse'
        folium.Marker(
            [row['latitude'], row['longitude']],
            popup=f"🏭 {row['warehouse_id']}",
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
            radius=6 + row['weight_kg']/5,
            popup=f"{row['order_id']}<br>{row['address_text'][:40]}",
            color=priority_colors.get(row['priority'], 'blue'),
            fill=True,
            fill_opacity=0.7
        ).add_to(m)
    
    # Heatmap
    heat_data = [[row['latitude'], row['longitude'], row['weight_kg']/10] for _, row in orders.iterrows()]
    plugins.HeatMap(heat_data, radius=15, blur=10).add_to(m)
    
    m.get_root().html.add_child(folium.Element(legend_html))
    
    map_file = 'smart_logistics_map.html'
    m.save(map_file)
    webbrowser.open('file://' + os.path.realpath(map_file))
    print(f"✅ Đã tạo bản đồ: {map_file}")

# ================= HIỂN THỊ BẢNG =================
def show_tables():
    print("\n" + "="*80)
    print("📊 DỮ LIỆU DATABASE")
    print("="*80)
    
    conn = connect_db()
    if not conn:
        return
    
    # Orders
    orders = pd.read_sql("SELECT order_id, weight_kg, priority, order_value, address_text FROM orders LIMIT 10", conn)
    print("\n📦 10 ĐƠN HÀNG ĐẦU TIÊN:")
    print(orders.to_string(index=False))
    
    # Shipper
    shippers = pd.read_sql("SELECT shipper_id, name, rating, status FROM shipper LIMIT 10", conn)
    print("\n🚚 10 SHIPPER ĐẦU TIÊN:")
    print(shippers.to_string(index=False))
    
    # History
    history = pd.read_sql("SELECT record_id, distance_km, traffic_level, actual_delivery_minutes FROM historical_records LIMIT 10", conn)
    print("\n📜 10 BẢN GHI LỊCH SỬ ĐẦU TIÊN:")
    print(history.to_string(index=False))
    
    conn.close()

# ================= MAIN =================
def main():
    print("=" * 60)
    print("🎯 SMART LOGISTICS VISUALIZER")
    print("=" * 60)
    
    while True:
        print("\n📋 CHỌN CHỨC NĂNG:")
        print("1. Hiển thị bảng dữ liệu")
        print("2. Vẽ biểu đồ thống kê")
        print("3. Vẽ bản đồ")
        print("4. Thoát")
        
        choice = input("\n👉 Nhập lựa chọn (1-4): ").strip()
        
        if choice == '1':
            show_tables()
        elif choice == '2':
            plot_statistics()
        elif choice == '3':
            create_map()
        elif choice == '4':
            print("👋 Tạm biệt!")
            break
        else:
            print("❌ Lựa chọn không hợp lệ. Vui lòng thử lại.")

if __name__ == "__main__":
    main()