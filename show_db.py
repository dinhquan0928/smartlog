import mysql.connector
from datetime import datetime

# Kết nối database
conn = mysql.connector.connect(
    host='localhost',
    user='root',
    password='2809',
    database='smart_logistics'
)

cursor = conn.cursor(dictionary=True)

print("=" * 100)
print("                     SMART LOGISTICS DATABASE - ĐẦY ĐỦ DỮ LIỆU")
print("=" * 100)

# ================ 1. BẢNG WAREHOUSE (50 KHO) ====================
print("\n📦 1. DANH SÁCH 50 KHO HÀNG (WAREHOUSE)")
print("=" * 80)
cursor.execute("SELECT * FROM warehouse")
warehouse = cursor.fetchall()
print(f"✅ Tổng số kho: {len(warehouse)}\n")
print(f"{'ID':<12} {'Latitude':<12} {'Longitude':<12} {'Capacity(kg)':<14} {'Type':<8} {'Queue(min)':<12} {'Status':<12}")
print("-" * 80)
for row in warehouse:
    print(f"{row['warehouse_id']:<12} {row['latitude']:<12} {row['longitude']:<12} {row['capacity_kg']:<14} {row['warehouse_type']:<8} {row['queue_time_min']:<12} {row['status']:<12}")

# ================ 2. BẢNG SHIPPER (50 TÀI XẾ) ====================
print("\n" + "=" * 100)
print("🛵 2. DANH SÁCH 50 SHIPPER (TÀI XẾ GIAO HÀNG)")
print("=" * 80)
cursor.execute("SELECT * FROM shipper")
shippers = cursor.fetchall()
print(f"✅ Tổng số tài xế: {len(shippers)}\n")
print(f"{'ID':<12} {'Họ tên':<25} {'Latitude':<12} {'Longitude':<12} {'Loại xe':<12} {'Nhiên liệu':<12} {'Tải trọng':<12} {'Tốc độ':<10} {'Rating':<8} {'Status':<12}")
print("-" * 120)
for row in shippers:
    print(f"{row['shipper_id']:<12} {row['name']:<25} {row['latitude']:<12} {row['longitude']:<12} {row['vehicle_type']:<12} {row['fuel_level']:<12} {row['max_weight_kg']:<12} {row['speed_kmph']:<10} {row['rating']:<8} {row['status']:<12}")

# ================ 3. BẢNG ORDERS (50 ĐƠN HÀNG) ====================
print("\n" + "=" * 100)
print("📋 3. DANH SÁCH 50 ĐƠN HÀNG (ORDERS)")
print("=" * 80)
cursor.execute("SELECT * FROM orders")
orders = cursor.fetchall()
print(f"✅ Tổng số đơn hàng: {len(orders)}\n")
print(f"{'ID':<12} {'Latitude':<12} {'Longitude':<12} {'Đặt lúc':<20} {'Kg':<8} {'Priority':<10} {'Hạn giao':<20} {'Zone':<6} {'Địa chỉ':<40} {'Giá trị':<12} {'Note':<20}")
print("-" * 200)
for row in orders:
    note_display = row['Note'][:18] if row['Note'] else 'NULL'
    print(f"{row['order_id']:<12} {row['latitude']:<12} {row['longitude']:<12} {str(row['placed_at']):<20} {row['weight_kg']:<8} {row['priority']:<10} {str(row['delivery_deadline']):<20} {row['zone_id']:<6} {row['address_text'][:38]:<40} {row['order_value']:<12} {note_display:<20}")

# ================ 4. BẢNG HISTORICAL_RECORDS (50 LỊCH SỬ) ====================
print("\n" + "=" * 100)
print("📜 4. DANH SÁCH 50 LỊCH SỬ GIAO HÀNG (HISTORICAL RECORDS)")
print("=" * 80)
cursor.execute("SELECT * FROM historical_records")
history = cursor.fetchall()
print(f"✅ Tổng số bản ghi: {len(history)}\n")
print(f"{'ID':<12} {'Km':<8} {'Traffic':<10} {'Giờ':<8} {'Số điểm dừng':<14} {'Thời gian thực':<18} {'Shipper':<10} {'Kho':<8} {'Delay(phút)':<14} {'Lý do delay':<20}")
print("-" * 120)
for row in history:
    print(f"{row['record_id']:<12} {row['distance_km']:<8} {row['traffic_level']:<10} {row['time_of_day']:<8} {row['number_of_stops']:<14} {row['actual_delivery_minutes']:<18} {row['shipper_id']:<10} {row['warehouse_id']:<8} {row['delay_minutes']:<14} {row['delay_reason']:<20}")

# ================ 5. THỐNG KÊ TỔNG HỢP ====================
print("\n" + "=" * 100)
print("📊 5. THỐNG KÊ TỔNG HỢP")
print("=" * 80)

# Thống kê delay_reason
cursor.execute("""
    SELECT delay_reason, COUNT(*) as count 
    FROM historical_records 
    GROUP BY delay_reason 
    ORDER BY count DESC
""")
delay_stats = cursor.fetchall()
print("\n📌 LÝ DO TRỄ HÀNG:")
for row in delay_stats:
    bar = "█" * int(row['count'] / 2)
    print(f"   {row['delay_reason']:25} : {row['count']:2} lần {bar}")

# Thống kê trạng thái shipper
cursor.execute("""
    SELECT status, COUNT(*) as count 
    FROM shipper 
    GROUP BY status
""")
shipper_stats = cursor.fetchall()
print("\n📌 TRẠNG THÁI SHIPPER:")
for row in shipper_stats:
    bar = "█" * row['count']
    print(f"   {row['status']:15} : {row['count']:2} tài xế {bar}")

# Thống kê loại kho
cursor.execute("""
    SELECT warehouse_type, COUNT(*) as count 
    FROM warehouse 
    GROUP BY warehouse_type
""")
warehouse_stats = cursor.fetchall()
print("\n📌 LOẠI KHO:")
for row in warehouse_stats:
    bar = "█" * row['count']
    print(f"   {row['warehouse_type']:10} : {row['count']:2} kho {bar}")

# Thống kê loại xe
cursor.execute("""
    SELECT vehicle_type, COUNT(*) as count, AVG(rating) as avg_rating
    FROM shipper 
    GROUP BY vehicle_type
""")
vehicle_stats = cursor.fetchall()
print("\n📌 LOẠI XE:")
for row in vehicle_stats:
    print(f"   {row['vehicle_type']:12} : {row['count']:2} xe - Rating TB: {row['avg_rating']:.2f}")

# Thống kê priority orders
cursor.execute("""
    SELECT priority, COUNT(*) as count 
    FROM orders 
    GROUP BY priority 
    ORDER BY priority
""")
priority_stats = cursor.fetchall()
print("\n📌 MỨC ĐỘ ƯU TIÊN ĐƠN HÀNG:")
for row in priority_stats:
    bar = "█" * row['count']
    prio_name = "Cao (1)" if row['priority'] == 1 else "TB (2)" if row['priority'] == 2 else "Thấp (3)"
    print(f"   {prio_name:15} : {row['count']:2} đơn {bar}")

# Tổng giá trị đơn hàng
cursor.execute("SELECT SUM(order_value) as total_value FROM orders")
total_value = cursor.fetchone()
print(f"\n💰 TỔNG GIÁ TRỊ ĐƠN HÀNG: {total_value['total_value']:,.0f} VND")

# Tỷ lệ giao hàng đúng giờ
cursor.execute("""
    SELECT 
        SUM(CASE WHEN delay_minutes = 0 THEN 1 ELSE 0 END) as on_time,
        COUNT(*) as total
    FROM historical_records
""")
on_time_stats = cursor.fetchone()
on_time_rate = (on_time_stats['on_time'] / on_time_stats['total']) * 100
print(f"⏰ TỶ LỆ GIAO HÀNG ĐÚNG GIỜ: {on_time_rate:.1f}% ({on_time_stats['on_time']}/{on_time_stats['total']})")

# Đóng kết nối
cursor.close()
conn.close()

print("\n" + "=" * 100)
print("✅ HOÀN THÀNH HIỂN THỊ ĐẦY ĐỦ 50 BẢN GHI MỖI BẢNG!")
print("=" * 100)