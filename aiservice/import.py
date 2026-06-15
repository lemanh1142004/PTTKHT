# # import json
# # from sqlalchemy import create_engine, text

# # # 1. Cấu hình kết nối (Dựa trên car_db của bạn)
# # DB_URL = "postgresql+psycopg2://postgres:123456@localhost:5432/car_db"
# # engine = create_engine(DB_URL)

# # def import_json_to_db():
# #     # 2. Đọc file JSON vừa cào được
# #     try:
# #         with open('sach_data_oto.json', 'r', encoding='utf-8') as f:
# #             cars = json.load(f)
# #     except FileNotFoundError:
# #         print("❌ Không tìm thấy file sach_data_oto.json")
# #         return

# #     print(f"🔄 Bắt đầu đẩy {len(cars)} xe vào database...")

# #     # 3. Kết nối và chèn dữ liệu
# #     with engine.connect() as connection:
# #         for car in cars:
# #             # Câu lệnh SQL INSERT (Sử dụng tên cột khớp với ảnh pgAdmin của bạn)
# #             query = text("""
# #                 INSERT INTO du_lieu_oto (ma_tin, tieu_de, gia, url_hinh_anh, nam_sx, so_km_da_di, url)
# #                 VALUES (:ma_tin, :tieu_de, :gia, :url_hinh_anh, :nam_sx, :so_km_da_di, :url)
# #                 ON CONFLICT (ma_tin) DO NOTHING;
# #             """)
            
# #             try:
# #                 connection.execute(query, {
# #                     "ma_tin": car.get("ma_tin"),
# #                     "tieu_de": car.get("tieu_de"),
# #                     "gia": car.get("gia"),
# #                     "url_hinh_anh": car.get("url_hinh_anh"),
# #                     "nam_sx": car.get("nam_sx"),
# #                     "so_km_da_di": car.get("so_km_da_di"),
# #                     "url": car.get("url")
# #                 })
# #             except Exception as e:
# #                 print(f"⚠️ Lỗi khi chèn tin {car.get('ma_tin')}: {e}")
        
# #         connection.commit()
# #     print("✅ Hoàn thành! Dữ liệu đã được cập nhật vào pgAdmin.")

# # if __name__ == "__main__":
# #     import_json_to_db()

# # import json
# # from sqlalchemy import create_engine, text

# # # 1. Cấu hình kết nối (Sửa lại pass nếu cần)
# # DB_URL = "postgresql+psycopg2://postgres:123456@localhost:5432/car_db"
# # engine = create_engine(DB_URL)

# # # 🔥 HÀM "BÓI" THÔNG TIN TỪ TIÊU ĐỀ CHO AI
# # def parse_extra_info(title):
# #     title_lower = str(title).lower()
    
# #     # Bắt Hộp số
# #     hop_so = "Tự động" if "at" in title_lower else ("Số sàn" if "mt" in title_lower else "Tự động")
    
# #     # Bắt Nhiên liệu
# #     nhien_lieu = "Dầu" if "dầu" in title_lower else ("Điện" if "điện" in title_lower or "vf" in title_lower else "Xăng")
    
# #     # Bắt Kiểu dáng
# #     kieu_dang = ""
# #     if any(k in title_lower for k in ["suv", "cross", "cx", "everest", "fortuner", "cr-v"]): kieu_dang = "SUV"
# #     elif any(k in title_lower for k in ["sedan", "vios", "accent", "city", "camry", "mazda 3"]): kieu_dang = "Sedan"
# #     elif any(k in title_lower for k in ["hatchback", "morning", "fadil", "i10", "spark"]): kieu_dang = "Hatchback"
# #     elif any(k in title_lower for k in ["mpv", "xpander", "innova", "carnival", "carens"]): kieu_dang = "MPV"
# #     elif any(k in title_lower for k in ["bán tải", "ranger", "triton", "colorado", "navara"]): kieu_dang = "Bán tải"

# #     return hop_so, nhien_lieu, kieu_dang

# # def import_json_to_db():
# #     try:
# #         # Nếu file của bạn đổi tên thành sach_data_oto_2.json thì nhớ sửa ở đây nhé!
# #         with open('sach_data_oto.json', 'r', encoding='utf-8') as f:
# #             cars = json.load(f)
# #     except FileNotFoundError:
# #         print("❌ Không tìm thấy file sach_data_oto.json")
# #         return

# #     print(f"🔄 Bắt đầu đẩy {len(cars)} xe siêu sạch vào database...")

# #     with engine.connect() as connection:
# #         # 🔥 QUAN TRỌNG: Dọn sạch bảng cũ để tránh trùng lặp rác
# #         try:
# #             connection.execute(text("TRUNCATE TABLE du_lieu_oto RESTART IDENTITY;"))
# #             print("🧹 Đã dọn dẹp sạch sẽ dữ liệu cũ!")
# #         except Exception as e:
# #             print("⚠️ Không thể dọn bảng (có thể bảng rỗng), tiếp tục chèn...")

# #         for car in cars:
# #             tieu_de = car.get("tieu_de", "")
# #             hop_so, nhien_lieu, kieu_dang = parse_extra_info(tieu_de)

# #             # Đẩy FULL đầy đủ tất cả các trường cho AI học
# #             query = text("""
# #                 INSERT INTO du_lieu_oto 
# #                 (ma_tin, tieu_de, gia, url_hinh_anh, nam_sx, so_km_da_di, url, hop_so, nhien_lieu, kieu_dang)
# #                 VALUES 
# #                 (:ma_tin, :tieu_de, :gia, :url_hinh_anh, :nam_sx, :so_km_da_di, :url, :hop_so, :nhien_lieu, :kieu_dang)
# #             """)
            
# #             try:
# #                 connection.execute(query, {
# #                     "ma_tin": car.get("ma_tin"),
# #                     "tieu_de": tieu_de,
# #                     "gia": car.get("gia"),
# #                     "url_hinh_anh": car.get("url_hinh_anh"),
# #                     "nam_sx": car.get("nam_sx"),
# #                     "so_km_da_di": car.get("so_km_da_di"),
# #                     "url": car.get("url"),
# #                     "hop_so": hop_so,
# #                     "nhien_lieu": nhien_lieu,
# #                     "kieu_dang": kieu_dang
# #                 })
# #             except Exception as e:
# #                 print(f"⚠️ Lỗi khi chèn tin {car.get('ma_tin')}: {e}")
        
# #         connection.commit()
# #     print("✅ HOÀN THÀNH! Database của bạn giờ đã sẵn sàng 100% cho AI hoạt động.")

# # if __name__ == "__main__":
# #     import_json_to_db()

# import json
# from sqlalchemy import create_engine, text

# # 1. Cấu hình kết nối (Sửa lại pass nếu cần)
# DB_URL = "postgresql+psycopg2://postgres:123456@localhost:5432/car_db"
# engine = create_engine(DB_URL)

# # 🔥 HÀM "BÓI" THÔNG TIN TỪ TIÊU ĐỀ CHO AI
# def parse_extra_info(title):
#     title_lower = str(title).lower()
    
#     # Bắt Hộp số
#     hop_so = "Tự động" if "at" in title_lower else ("Số sàn" if "mt" in title_lower else "Tự động")
    
#     # Bắt Nhiên liệu
#     nhien_lieu = "Dầu" if "dầu" in title_lower else ("Điện" if "điện" in title_lower or "vf" in title_lower else "Xăng")
    
#     # Bắt Kiểu dáng
#     kieu_dang = ""
#     if any(k in title_lower for k in ["suv", "cross", "cx", "everest", "fortuner", "cr-v"]): kieu_dang = "SUV"
#     elif any(k in title_lower for k in ["sedan", "vios", "accent", "city", "camry", "mazda 3"]): kieu_dang = "Sedan"
#     elif any(k in title_lower for k in ["hatchback", "morning", "fadil", "i10", "spark"]): kieu_dang = "Hatchback"
#     elif any(k in title_lower for k in ["mpv", "xpander", "innova", "carnival", "carens"]): kieu_dang = "MPV"
#     elif any(k in title_lower for k in ["bán tải", "ranger", "triton", "colorado", "navara"]): kieu_dang = "Bán tải"

#     return hop_so, nhien_lieu, kieu_dang

# def import_json_to_db():
#     try:
#         with open('sach_data_oto.json', 'r', encoding='utf-8') as f:
#             cars = json.load(f)
#     except FileNotFoundError:
#         print("❌ Không tìm thấy file sach_data_oto.json")
#         return

#     print(f"🔄 Bắt đầu đẩy {len(cars)} xe siêu sạch vào database...")

#     with engine.connect() as connection:
#         # 🔥 QUAN TRỌNG: Dọn sạch bảng cũ để tránh trùng lặp rác
#         try:
#             connection.execute(text("TRUNCATE TABLE du_lieu_oto RESTART IDENTITY;"))
#             print("🧹 Đã dọn dẹp sạch sẽ dữ liệu cũ!")
#         except Exception as e:
#             print("⚠️ Không thể dọn bảng (có thể bảng rỗng), tiếp tục chèn...")

#         for car in cars:
#             tieu_de = car.get("tieu_de", "")
#             hop_so, nhien_lieu, kieu_dang = parse_extra_info(tieu_de)

#             # CẬP NHẬT: Thêm xuat_xu, tinh_trang, dia_diem vào câu query
#             query = text("""
#                 INSERT INTO du_lieu_oto 
#                 (ma_tin, tieu_de, gia, url_hinh_anh, nam_sx, so_km_da_di, url, hop_so, nhien_lieu, kieu_dang, xuat_xu, tinh_trang, dia_diem)
#                 VALUES 
#                 (:ma_tin, :tieu_de, :gia, :url_hinh_anh, :nam_sx, :so_km_da_di, :url, :hop_so, :nhien_lieu, :kieu_dang, :xuat_xu, :tinh_trang, :dia_diem)
#             """)
            
#             try:
#                 connection.execute(query, {
#                     "ma_tin": car.get("ma_tin"),
#                     "tieu_de": tieu_de,
#                     "gia": car.get("gia"),
#                     "url_hinh_anh": car.get("url_hinh_anh"),
#                     "nam_sx": car.get("nam_sx"),
#                     "so_km_da_di": car.get("so_km_da_di"),
#                     "url": car.get("url"),
#                     "hop_so": hop_so,
#                     "nhien_lieu": nhien_lieu,
#                     "kieu_dang": kieu_dang,
#                     "xuat_xu": car.get("xuat_xu"),     # Lấy từ JSON
#                     "tinh_trang": car.get("tinh_trang"), # Lấy từ JSON
#                     "dia_diem": car.get("dia_diem")      # Lấy từ JSON
#                 })
#             except Exception as e:
#                 print(f"⚠️ Lỗi khi chèn tin {car.get('ma_tin')}: {e}")
        
#         connection.commit()
#     print("✅ HOÀN THÀNH! Database của bạn giờ đã sẵn sàng 100% cho AI hoạt động.")

# if __name__ == "__main__":
#     import_json_to_db()


"""
=============================================================
  SCRIPT IMPORT DỮ LIỆU JSON VÀO POSTGRESQL (AUTO-MAPPING)
=============================================================
- Đọc file JSON từ Super Crawler.
- Dùng hàm .get() để lấy dữ liệu (chống crash nếu thiếu cột).
- Có thanh đếm tiến độ và báo cáo lỗi rõ ràng.
"""

import json
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

# ==========================================
# 1. CẤU HÌNH KẾT NỐI DATABASE
# ==========================================
# Đảm bảo mật khẩu và tên DB (car_db) chính xác với máy của bạn
DB_URL = "postgresql+psycopg2://postgres:123456@localhost:5432/car_db"

# Khởi tạo engine kết nối (Tắt echo để terminal không bị rối)
engine = create_engine(DB_URL, echo=False)

def import_json_to_db():
    # File JSON được sinh ra từ bước cào dữ liệu (Super Crawler)
    file_name = 'du_lieu_oto.json'
    
    # ==========================================
    # 2. ĐỌC DỮ LIỆU TỪ FILE
    # ==========================================
    try:
        with open(file_name, 'r', encoding='utf-8') as f:
            cars = json.load(f)
    except FileNotFoundError:
        print(f"❌ Không tìm thấy file {file_name}. Vui lòng chạy crawler trước!")
        return
    except json.JSONDecodeError:
        print(f"❌ File {file_name} bị lỗi định dạng. Hãy xóa đi và crawl lại!")
        return

    print(f"🔄 Đã đọc thành công {len(cars)} xe. Bắt đầu đẩy vào Database...")

    success_count = 0
    error_count = 0

    # ==========================================
    # 3. KẾT NỐI VÀ CHÈN DỮ LIỆU
    # ==========================================
    with engine.connect() as connection:
        for car in cars:
            # Dùng SQL chuẩn, khai báo biến bằng :ten_bien
            query = text("""
                INSERT INTO du_lieu_oto 
                (ma_tin, tieu_de, gia, url_hinh_anh, nam_sx, so_km_da_di, url, 
                 hop_so, nhien_lieu, kieu_dang, xuat_xu, tinh_trang, dia_diem)
                VALUES 
                (:ma_tin, :tieu_de, :gia, :url_hinh_anh, :nam_sx, :so_km_da_di, :url, 
                 :hop_so, :nhien_lieu, :kieu_dang, :xuat_xu, :tinh_trang, :dia_diem)
            """)
            
            # ĐÓNG GÓI PARAMETERS: 
            # Dùng hàm car.get("tên_key", "") -> Nếu key không tồn tại, tự gán giá trị ""
            # Kỹ thuật này giúp script KHÔNG BAO GIỜ BỊ CRASH dù dữ liệu web có bị thiếu cột
            params = {
                "ma_tin": car.get("ma_tin", ""),
                "tieu_de": car.get("tieu_de", ""),
                "gia": car.get("gia", ""),
                "url_hinh_anh": car.get("url_hinh_anh", ""),
                "nam_sx": car.get("nam_sx", ""),
                "so_km_da_di": car.get("so_km_da_di", ""),
                "url": car.get("url", ""),
                "hop_so": car.get("hop_so", ""),         
                "nhien_lieu": car.get("nhien_lieu", ""), 
                "kieu_dang": car.get("kieu_dang", ""),   
                "xuat_xu": car.get("xuat_xu", ""),       
                "tinh_trang": car.get("tinh_trang", ""), 
                "dia_diem": car.get("dia_diem", "")      
            }

            try:
                # Thực thi câu lệnh Insert
                connection.execute(query, params)
                success_count += 1
                
                # In trạng thái tiến độ theo thời gian thực (đè dòng)
                print(f"⏳ Đang import: {success_count}/{len(cars)}", end="\r")
                
            except SQLAlchemyError as e:
                # Nếu lỗi (Ví dụ: Trùng URL nếu set Unique, hoặc thiếu field Not Null)
                error_count += 1
                # Bạn có thể bật dòng dưới để debug lỗi chi tiết nếu cần
                # print(f"Lỗi bản ghi {car.get('tieu_de')}: {e}")
                pass

        # 🔥 QUAN TRỌNG: Phải gọi lệnh commit() thì dữ liệu mới thực sự được ghi vào đĩa
        connection.commit()

    # ==========================================
    # 4. TỔNG KẾT
    # ==========================================
    print("\n" + "="*45)
    print("✅ QUÁ TRÌNH IMPORT KẾT THÚC!")
    print(f"   - 🟢 Thêm thành công: {success_count} xe")
    print(f"   - 🔴 Thất bại / Trùng lặp: {error_count} xe")
    print("="*45)

if __name__ == "__main__":
    import_json_to_db()