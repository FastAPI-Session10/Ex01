# ==============================================================================
# PHÂN TÍCH LỖI VÀ CÁCH KHẮC PHỤC (VDCB1 - Session 10)
# ==============================================================================
# 1. Hành vi lỗi: Thiếu lệnh xác thực lưu dữ liệu
#    - Hậu quả: Dữ liệu chỉ nằm trong Session tạm thời, transaction bị hủy, 
#      bảng products hoàn toàn trống rỗng.
#    - Khắc phục: Thêm lệnh `db.commit()` sau khi add (kèm `db.refresh()` 
#      để cập nhật ID).
#
# 2. Hành vi lỗi: Không giải phóng/đóng Session
#    - Hậu quả: Trạng thái kết nối bị treo. Khi nhận nhiều request, 
#      Connection Pool cạn kiệt dẫn đến sập ứng dụng.
#    - Khắc phục: Quản lý Session bằng Dependency (`Depends` với `yield`) 
#      để FastAPI tự động gọi `db.close()`.
#
# 3. Hành vi lỗi: Trả về sai HTTP Status Code (Mặc định là 200)
#    - Hậu quả: Vi phạm tiêu chuẩn RESTful API cho tác vụ POST 
#      (yêu cầu mã 201 Created).
#    - Khắc phục: Bổ sung `status_code=status.HTTP_201_CREATED` 
#      vào decorator `@app.post`.
# ==============================================================================

from fastapi import FastAPI, status, Depends
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import declarative_base, sessionmaker, Session

DATABASE_URL = "mysql+pymysql://root:password@localhost:3306/ecommerce_db"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class ProductModel(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(50), unique=True, nullable=False)
    name = Column(String(255), nullable=False)
    price = Column(Float, nullable=False)

class ProductCreate(BaseModel):
    sku: str
    name: str
    price: float

app = FastAPI()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/products", status_code=status.HTTP_201_CREATED)
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    new_product = ProductModel(
        sku=product.sku,
        name=product.name,
        price=product.price
    )
    
    db.add(new_product)
    db.commit()
    db.refresh(new_product)
    
    return {
        "message": "Product created successfully",
        "data": {
            "id": new_product.id,
            "sku": new_product.sku, 
            "name": new_product.name
        }
    }