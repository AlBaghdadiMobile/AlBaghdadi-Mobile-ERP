from __future__ import annotations
import calendar, hashlib, hmac, json, secrets, shutil, sqlite3
from datetime import date, datetime
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Optional, Dict, List, Set

from fastapi import FastAPI, Depends, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, Field
from starlette.staticfiles import StaticFiles

from .db import connect, initialize, transaction, rows, one
from .paths import data_root, database_path, resource_root

SESSIONS: Dict[str, int] = {}


def hash_password(password: str, salt: Optional[bytes] = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 310_000)
    return f"pbkdf2_sha256${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt_hex, hash_hex = stored.split("$", 2)
        if scheme != "pbkdf2_sha256":
            return False
        computed = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 310_000).hex()
        return hmac.compare_digest(computed, hash_hex)
    except Exception:
        return False


def money(v: Any) -> float:
    try:
        return round(float(v or 0), 2)
    except (TypeError, ValueError):
        raise HTTPException(422, "قيمة مالية غير صحيحة.")


def next_month(d: date) -> date:
    year, month = d.year, d.month + 1
    if month > 12:
        year, month = year + 1, 1
    return date(year, month, min(d.day, calendar.monthrange(year, month)[1]))


def receipt(prefix: str) -> str:
    return f"{prefix}-{datetime.now():%y%m%d-%H%M%S}-{secrets.randbelow(900)+100}"


class SetupBody(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    username: str = Field(min_length=3, max_length=40)
    password: str = Field(min_length=8, max_length=128)

class LoginBody(BaseModel):
    username: str
    password: str

class CustomerBody(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    phone: str = ""
    national_id: str = ""
    address: str = ""
    notes: str = ""

class PhoneBody(BaseModel):
    imei: str = Field(min_length=5, max_length=40)
    imei2: str = ""
    brand: str
    model: str
    storage: str = ""
    color: str = ""
    condition: str = "new"
    cost_price: float = Field(ge=0)
    sale_price: float = Field(ge=0)
    supplier_id: Optional[int] = None
    notes: str = ""

class UsedPurchaseBody(BaseModel):
    seller_name: str = Field(min_length=2, max_length=150)
    seller_phone: str = ""
    seller_national_id: str = ""
    seller_address: str = ""
    brand: str
    model: str
    imei: str = Field(min_length=5, max_length=40)
    storage: str = ""
    color: str = ""
    condition_grade: str = "جيد جداً"
    agreed_price: float = Field(gt=0)
    paid_amount: float = Field(ge=0)
    payment_method: str = "cash"
    sale_price: float = Field(gt=0)
    notes: str = ""

class AccessoryBody(BaseModel):
    name: str
    category: str = ""
    sku: str = ""
    barcode: str = ""
    quantity: float = Field(ge=0)
    min_quantity: float = Field(ge=0, default=0)
    cost_price: float = Field(ge=0)
    sale_price: float = Field(ge=0)
    supplier_id: Optional[int] = None

class SupplierBody(BaseModel):
    name: str
    phone: str = ""
    address: str = ""
    notes: str = ""

class GuarantorBody(BaseModel):
    full_name: str
    phone: str = ""
    national_id: str = ""
    address: str = ""
    notes: str = ""

class SaleItem(BaseModel):
    item_type: str
    item_id: int
    quantity: float = Field(gt=0)
    unit_price: float = Field(ge=0)

class SaleBody(BaseModel):
    customer_id: Optional[int] = None
    sale_type: str = "cash"
    discount: float = Field(ge=0, default=0)
    paid_amount: float = Field(ge=0)
    payment_method: str = "cash"
    months: int = Field(default=1, ge=1, le=60)
    first_due_date: str = Field(default_factory=lambda: date.today().isoformat())
    guarantor_ids: List[int] = Field(default_factory=list, max_items=3)
    items: List[SaleItem] = Field(min_items=1)
    notes: str = ""

class CollectBody(BaseModel):
    amount: float = Field(gt=0)
    payment_method: str = "cash"
    notes: str = ""

class ExpenseBody(BaseModel):
    category: str
    description: str
    amount: float = Field(gt=0)
    payment_method: str = "cash"
    expense_date: str = Field(default_factory=lambda: date.today().isoformat())


@asynccontextmanager
async def app_lifespan(_app: FastAPI):
    initialize()
    yield

app = FastAPI(title="معرض البغدادي - SQLite محلي", docs_url=None, redoc_url=None, openapi_url=None, lifespan=app_lifespan)


def authenticated(authorization: Optional[str] = Header(default=None)) -> int:
    token = authorization[7:] if authorization and authorization.startswith("Bearer ") else (authorization or "")
    user_id = SESSIONS.get(token)
    if not user_id:
        raise HTTPException(401, "انتهت جلسة الدخول. سجل الدخول مرة أخرى.")
    return user_id

@app.get("/api/health")
def health():
    return {"ok": True, "app": "معرض البغدادي", "database": "SQLite", "offline": True}

@app.get("/api/auth/status")
def auth_status():
    count = one("SELECT COUNT(*) n FROM users WHERE active=1")
    return {"setup_required": not bool(count and count["n"])}

@app.post("/api/auth/setup")
def auth_setup(body: SetupBody):
    with transaction() as con:
        count = con.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if count:
            raise HTTPException(409, "تم إعداد البرنامج بالفعل. سجل الدخول.")
        cur = con.execute("INSERT INTO users(full_name,username,password_hash,role) VALUES(?,?,?,'owner')", (body.full_name, body.username.strip(), hash_password(body.password)))
        user_id = cur.lastrowid
    token = secrets.token_urlsafe(36)
    SESSIONS[token] = user_id
    return {"token": token, "user": {"id": user_id, "full_name": body.full_name, "role": "owner"}}

@app.post("/api/auth/login")
def auth_login(body: LoginBody):
    user = one("SELECT * FROM users WHERE username=? AND active=1", (body.username.strip(),))
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(401, "اسم المستخدم أو كلمة المرور غير صحيحة.")
    token = secrets.token_urlsafe(36)
    SESSIONS[token] = user["id"]
    return {"token": token, "user": {"id": user["id"], "full_name": user["full_name"], "role": user["role"]}}

@app.post("/api/auth/logout")
def auth_logout(user_id: int = Depends(authenticated), authorization: Optional[str] = Header(default=None)):
    token = authorization[7:] if authorization and authorization.startswith("Bearer ") else (authorization or "")
    SESSIONS.pop(token, None)
    return {"ok": True}

@app.get("/api/dashboard")
def dashboard(user_id: int = Depends(authenticated)):
    today = date.today().isoformat()
    sales = one("SELECT COALESCE(SUM(total),0) total, COALESCE(SUM(total-(SELECT COALESCE(SUM(si.unit_cost*si.quantity),0) FROM sale_items si WHERE si.sale_id=sales.id)),0) gross FROM sales WHERE date(created_at)=?", (today,))
    cash = one("SELECT COALESCE(SUM(CASE WHEN direction='in' THEN amount ELSE -amount END),0) balance FROM cash_movements WHERE payment_method='cash'")
    phones = one("SELECT COUNT(*) n FROM phones WHERE status='in_stock'")
    acc = one("SELECT COALESCE(SUM(quantity),0) n FROM accessories WHERE active=1")
    receivable = one("SELECT COALESCE(SUM(remaining),0) n FROM sales WHERE remaining>0")
    overdue = one("SELECT COUNT(*) n FROM installments WHERE status IN ('pending','partial','overdue') AND due_date<?", (today,))
    month = rows("SELECT strftime('%d',created_at) day, SUM(total) total FROM sales WHERE created_at >= date('now','start of month') GROUP BY strftime('%d',created_at) ORDER BY day")
    return {"today_sales": sales["total"], "today_gross": sales["gross"], "cash_balance": cash["balance"], "phones_in_stock": phones["n"], "accessory_units": acc["n"], "receivables": receivable["n"], "overdue_count": overdue["n"], "month_sales": month}

@app.get("/api/customers")
def get_customers(q: str = "", user_id: int = Depends(authenticated)):
    term = f"%{q.strip()}%"
    return rows("SELECT c.*, (SELECT COUNT(*) FROM sales s WHERE s.customer_id=c.id) sales_count, (SELECT COALESCE(SUM(remaining),0) FROM sales s WHERE s.customer_id=c.id) balance FROM customers c WHERE c.active=1 AND (c.full_name LIKE ? OR c.phone LIKE ? OR c.national_id LIKE ?) ORDER BY c.id DESC", (term, term, term))

@app.post("/api/customers")
def add_customer(body: CustomerBody, user_id: int = Depends(authenticated)):
    with transaction() as con:
        cur = con.execute("INSERT INTO customers(full_name,phone,national_id,address,notes) VALUES(?,?,?,?,?)", tuple(body.model_dump().values()))
        return dict(con.execute("SELECT * FROM customers WHERE id=?", (cur.lastrowid,)).fetchone())

@app.put("/api/customers/{customer_id}")
def update_customer(customer_id: int, body: CustomerBody, user_id: int = Depends(authenticated)):
    with transaction() as con:
        cur = con.execute("UPDATE customers SET full_name=?,phone=?,national_id=?,address=?,notes=? WHERE id=? AND active=1", (*body.model_dump().values(), customer_id))
        if not cur.rowcount: raise HTTPException(404, "العميل غير موجود.")
        return dict(con.execute("SELECT * FROM customers WHERE id=?", (customer_id,)).fetchone())

@app.get("/api/phones")
def get_phones(q: str = "", status: str = "", user_id: int = Depends(authenticated)):
    term = f"%{q.strip()}%"
    return rows("SELECT p.*, s.name supplier_name FROM phones p LEFT JOIN suppliers s ON s.id=p.supplier_id WHERE (p.imei LIKE ? OR p.brand LIKE ? OR p.model LIKE ?) AND (?='' OR p.status=?) ORDER BY p.id DESC", (term,term,term,status,status))

@app.post("/api/phones")
def add_phone(body: PhoneBody, user_id: int = Depends(authenticated)):
    if body.condition not in ("new", "used"): raise HTTPException(422, "حالة الجهاز غير صحيحة.")
    if one("SELECT id FROM phones WHERE imei=? OR (?<>'' AND imei2=?) OR (?<>'' AND (imei=? OR imei2=?))", (body.imei, body.imei2, body.imei2, body.imei2, body.imei2, body.imei2)):
        raise HTTPException(409, "رقم IMEI أو الرقم الإضافي مسجل بالفعل ولا يمكن تكراره.")
    with transaction() as con:
        cur = con.execute("INSERT INTO phones(imei,imei2,brand,model,storage,color,condition,cost_price,sale_price,supplier_id,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?)", tuple(body.model_dump().values()))
        phone_id = cur.lastrowid
        con.execute("INSERT INTO stock_movements(item_type,item_id,movement_type,quantity,unit_cost,reference_type,reference_id) VALUES('phone',?,'purchase',1,?,'phone',?)", (phone_id,body.cost_price,phone_id))
        return dict(con.execute("SELECT * FROM phones WHERE id=?", (phone_id,)).fetchone())

@app.post("/api/used-purchases")
def buy_used_phone(body: UsedPurchaseBody, user_id: int = Depends(authenticated)):
    if body.paid_amount > body.agreed_price:
        raise HTTPException(422, "المبلغ المدفوع لا يمكن أن يتجاوز سعر الشراء المتفق عليه.")
    if one("SELECT id FROM phones WHERE imei=?", (body.imei,)):
        raise HTTPException(409, "رقم IMEI مسجل بالفعل في المخزون أو سجل شراء سابق.")
    with transaction() as con:
        cur = con.execute("INSERT INTO used_purchases(seller_name,seller_phone,seller_national_id,seller_address,brand,model,imei,storage,color,condition_grade,agreed_price,paid_amount,payment_method,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (body.seller_name,body.seller_phone,body.seller_national_id,body.seller_address,body.brand,body.model,body.imei,body.storage,body.color,body.condition_grade,body.agreed_price,body.paid_amount,body.payment_method,body.notes))
        purchase_id = cur.lastrowid
        phone_cur = con.execute("INSERT INTO phones(imei,brand,model,storage,color,condition,cost_price,sale_price,status,used_purchase_id,notes) VALUES(?,?,?,?,?,'used',?,?, 'in_stock',?,?)", (body.imei,body.brand,body.model,body.storage,body.color,body.agreed_price,body.sale_price,purchase_id,body.notes))
        phone_id = phone_cur.lastrowid
        con.execute("UPDATE used_purchases SET phone_id=? WHERE id=?", (phone_id,purchase_id))
        if body.paid_amount > 0:
            con.execute("INSERT INTO cash_movements(direction,category,amount,payment_method,reference_type,reference_id,description) VALUES('out','شراء هاتف مستعمل',?,?, 'used_purchase',?,?)", (body.paid_amount,body.payment_method,purchase_id,f"شراء {body.brand} {body.model} من {body.seller_name}"))
        con.execute("INSERT INTO stock_movements(item_type,item_id,movement_type,quantity,unit_cost,reference_type,reference_id,notes) VALUES('phone',?,'used_purchase',1,?,'used_purchase',?,?)", (phone_id,body.agreed_price,purchase_id,body.notes))
        return {"purchase_id": purchase_id, "phone_id": phone_id, "message": "تم تسجيل شراء الهاتف وإضافته إلى مخزون المستعمل."}

@app.get("/api/accessories")
def get_accessories(q: str = "", user_id: int = Depends(authenticated)):
    term = f"%{q.strip()}%"
    return rows("SELECT a.*,s.name supplier_name FROM accessories a LEFT JOIN suppliers s ON s.id=a.supplier_id WHERE a.active=1 AND (a.name LIKE ? OR a.sku LIKE ? OR a.barcode LIKE ?) ORDER BY a.id DESC", (term,term,term))

@app.post("/api/accessories")
def add_accessory(body: AccessoryBody, user_id: int = Depends(authenticated)):
    with transaction() as con:
        cur = con.execute("INSERT INTO accessories(name,category,sku,barcode,quantity,min_quantity,cost_price,sale_price,supplier_id) VALUES(?,?,?,?,?,?,?,?,?)", tuple(body.model_dump().values()))
        if body.quantity:
            con.execute("INSERT INTO stock_movements(item_type,item_id,movement_type,quantity,unit_cost,reference_type,reference_id) VALUES('accessory',?,'opening',?,?, 'accessory',?)",(cur.lastrowid,body.quantity,body.cost_price,cur.lastrowid))
        return dict(con.execute("SELECT * FROM accessories WHERE id=?", (cur.lastrowid,)).fetchone())

@app.get("/api/suppliers")
def get_suppliers(user_id: int = Depends(authenticated)):
    return rows("SELECT * FROM suppliers WHERE active=1 ORDER BY name")

@app.post("/api/suppliers")
def add_supplier(body: SupplierBody, user_id: int = Depends(authenticated)):
    with transaction() as con:
        cur=con.execute("INSERT INTO suppliers(name,phone,address,notes) VALUES(?,?,?,?)",tuple(body.model_dump().values()))
        return dict(con.execute("SELECT * FROM suppliers WHERE id=?",(cur.lastrowid,)).fetchone())

@app.get("/api/guarantors")
def get_guarantors(q: str = "", user_id: int = Depends(authenticated)):
    term=f"%{q.strip()}%"
    return rows("SELECT * FROM guarantors WHERE full_name LIKE ? OR phone LIKE ? OR national_id LIKE ? ORDER BY id DESC",(term,term,term))

@app.post("/api/guarantors")
def add_guarantor(body: GuarantorBody, user_id: int = Depends(authenticated)):
    with transaction() as con:
        cur=con.execute("INSERT INTO guarantors(full_name,phone,national_id,address,notes) VALUES(?,?,?,?,?)",tuple(body.model_dump().values()))
        return dict(con.execute("SELECT * FROM guarantors WHERE id=?",(cur.lastrowid,)).fetchone())

@app.post("/api/sales")
def create_sale(body: SaleBody, user_id: int = Depends(authenticated)):
    if body.sale_type not in ("cash","installment"): raise HTTPException(422,"نوع البيع غير صحيح.")
    if len(set(body.guarantor_ids)) != len(body.guarantor_ids): raise HTTPException(422,"تم اختيار ضامن مكرر.")
    if body.sale_type == "installment" and not body.customer_id: raise HTTPException(422,"يجب اختيار العميل للبيع بالتقسيط.")
    if body.sale_type == "cash" and body.paid_amount <= 0: raise HTTPException(422,"أدخل المبلغ المدفوع.")
    if body.sale_type == "installment" and body.paid_amount < 0: raise HTTPException(422,"المقدم غير صحيح.")
    try: due = date.fromisoformat(body.first_due_date)
    except ValueError: raise HTTPException(422,"تاريخ أول قسط غير صحيح.")
    with transaction() as con:
        if body.customer_id and not con.execute("SELECT id FROM customers WHERE id=? AND active=1",(body.customer_id,)).fetchone(): raise HTTPException(404,"العميل غير موجود.")
        if body.sale_type == "installment":
            for gid in body.guarantor_ids:
                if not con.execute("SELECT id FROM guarantors WHERE id=?",(gid,)).fetchone(): raise HTTPException(404,"أحد الضامنين غير موجود.")
        subtotal = 0.0
        prepared=[]
        seen_phones: Set[int] = set()
        accessory_requested: Dict[int, float] = {}
        for item in body.items:
            if item.item_type == "phone":
                if item.quantity != 1: raise HTTPException(422,"كل هاتف برقم IMEI مستقل ويباع كوحدة واحدة.")
                if item.item_id in seen_phones: raise HTTPException(422,"لا يمكن إضافة الهاتف نفسه مرتين إلى الفاتورة.")
                seen_phones.add(item.item_id)
                p=con.execute("SELECT * FROM phones WHERE id=? AND status='in_stock'",(item.item_id,)).fetchone()
                if not p: raise HTTPException(409,"الهاتف غير موجود بالمخزون أو تم بيعه بالفعل.")
                desc=f"{p['brand']} {p['model']} {p['storage']} {p['color']}"
                prepared.append((item,p,desc,p['cost_price'],p['imei']))
            elif item.item_type == "accessory":
                a=con.execute("SELECT * FROM accessories WHERE id=? AND active=1",(item.item_id,)).fetchone()
                if not a: raise HTTPException(404,"الصنف غير موجود.")
                accessory_requested[item.item_id] = accessory_requested.get(item.item_id, 0.0) + item.quantity
                desc=a['name']; prepared.append((item,a,desc,a['cost_price'],''))
            else: raise HTTPException(422,"نوع صنف غير مدعوم.")
            subtotal += item.quantity * item.unit_price
        for accessory_id, requested_qty in accessory_requested.items():
            stock = con.execute("SELECT name,quantity FROM accessories WHERE id=? AND active=1", (accessory_id,)).fetchone()
            if not stock or stock["quantity"] < requested_qty:
                raise HTTPException(409, f"الكمية الإجمالية المطلوبة غير متاحة للصنف {stock['name'] if stock else accessory_id}.")
        total=round(subtotal-body.discount,2)
        if total < 0: raise HTTPException(422,"الخصم أكبر من قيمة الفاتورة.")
        if body.paid_amount > total: raise HTTPException(422,"المبلغ المدفوع أكبر من إجمالي الفاتورة.")
        if body.sale_type == 'cash' and body.paid_amount < total: raise HTTPException(422,"فاتورة الكاش يجب تسويتها بالكامل. استخدم التقسيط لتسجيل المتبقي.")
        remaining=round(total-body.paid_amount,2)
        if body.sale_type == 'installment' and remaining <= 0: raise HTTPException(422,"المبلغ الممول يجب أن يكون أكبر من صفر.")
        if body.sale_type == 'cash' and body.guarantor_ids: raise HTTPException(422,"الضامنون يضافون لعقود التقسيط فقط.")
        invoice=receipt('فاتورة')
        cur=con.execute("INSERT INTO sales(invoice_no,customer_id,sale_type,subtotal,discount,total,paid_amount,remaining,payment_method,notes,created_by) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(invoice,body.customer_id,body.sale_type,subtotal,body.discount,total,body.paid_amount,remaining,body.payment_method,body.notes,user_id))
        sale_id=cur.lastrowid
        for item,record,desc,cost,imei in prepared:
            line=round(item.quantity*item.unit_price,2)
            con.execute("INSERT INTO sale_items(sale_id,item_type,item_id,description,imei,quantity,unit_price,unit_cost,line_total) VALUES(?,?,?,?,?,?,?,?,?)",(sale_id,item.item_type,item.item_id,desc,imei,item.quantity,item.unit_price,cost,line))
            if item.item_type=='phone':
                con.execute("UPDATE phones SET status='sold',sold_at=CURRENT_TIMESTAMP WHERE id=? AND status='in_stock'",(item.item_id,))
            else:
                con.execute("UPDATE accessories SET quantity=quantity-? WHERE id=?",(item.quantity,item.item_id))
            con.execute("INSERT INTO stock_movements(item_type,item_id,movement_type,quantity,unit_cost,reference_type,reference_id) VALUES(?,?,'sale',?,?, 'sale',?)",(item.item_type,item.item_id,-item.quantity,cost,sale_id))
        if body.paid_amount:
            con.execute("INSERT INTO cash_movements(direction,category,amount,payment_method,reference_type,reference_id,description) VALUES('in','تحصيل فاتورة',?,?, 'sale',?,?)",(body.paid_amount,body.payment_method,sale_id,invoice))
        contract_id=None
        if body.sale_type=='installment':
            contract_no=receipt('عقد')
            cc=con.execute("INSERT INTO contracts(sale_id,customer_id,contract_no,down_payment,financed_amount,months,first_due_date) VALUES(?,?,?,?,?,?,?)",(sale_id,body.customer_id,contract_no,body.paid_amount,remaining,body.months,due.isoformat()))
            contract_id=cc.lastrowid
            for idx,gid in enumerate(body.guarantor_ids,1):
                con.execute("INSERT INTO contract_guarantors(contract_id,guarantor_id,ordinal) VALUES(?,?,?)",(contract_id,gid,idx))
            base=round(remaining/body.months,2); allocated=0
            for n in range(1,body.months+1):
                amount=round(remaining-allocated,2) if n==body.months else base
                allocated=round(allocated+amount,2)
                con.execute("INSERT INTO installments(contract_id,installment_no,due_date,amount) VALUES(?,?,?,?)",(contract_id,n,due.isoformat(),amount))
                due=next_month(due)
        return {"sale_id":sale_id,"invoice_no":invoice,"contract_id":contract_id,"total":total,"paid_amount":body.paid_amount,"remaining":remaining,"message":"تم حفظ الفاتورة بنجاح."}

@app.get("/api/sales")
def get_sales(q: str="",user_id: int=Depends(authenticated)):
    term=f"%{q.strip()}%"
    return rows("SELECT s.*,c.full_name customer_name FROM sales s LEFT JOIN customers c ON c.id=s.customer_id WHERE s.invoice_no LIKE ? OR c.full_name LIKE ? ORDER BY s.id DESC LIMIT 500",(term,term))

@app.get("/api/installments")
def get_installments(status: str="",user_id: int=Depends(authenticated)):
    today=date.today().isoformat()
    return rows("SELECT i.*,c.contract_no,cu.full_name customer_name,cu.phone customer_phone, s.invoice_no FROM installments i JOIN contracts c ON c.id=i.contract_id JOIN customers cu ON cu.id=c.customer_id JOIN sales s ON s.id=c.sale_id WHERE (?='' OR i.status=?) ORDER BY CASE WHEN i.due_date<? AND i.status!='paid' THEN 0 ELSE 1 END,i.due_date,i.id",(status,status,today))

@app.post("/api/installments/{installment_id}/collect")
def collect_installment(installment_id: int, body: CollectBody, user_id: int=Depends(authenticated)):
    with transaction() as con:
        inst=con.execute("SELECT i.*,c.sale_id FROM installments i JOIN contracts c ON c.id=i.contract_id WHERE i.id=?",(installment_id,)).fetchone()
        if not inst: raise HTTPException(404,"القسط غير موجود.")
        balance=round(inst['amount']-inst['paid_amount'],2)
        if body.amount>balance: raise HTTPException(422,"المبلغ أكبر من المتبقي على هذا القسط.")
        receipt_no=receipt('إيصال')
        con.execute("INSERT INTO installment_payments(installment_id,amount,payment_method,receipt_no,notes,created_by) VALUES(?,?,?,?,?,?)",(installment_id,body.amount,body.payment_method,receipt_no,body.notes,user_id))
        paid=round(inst['paid_amount']+body.amount,2)
        status='paid' if paid>=inst['amount'] else 'partial'
        con.execute("UPDATE installments SET paid_amount=?,status=? WHERE id=?",(paid,status,installment_id))
        con.execute("UPDATE sales SET paid_amount=paid_amount+?,remaining=MAX(0,remaining-?) WHERE id=?",(body.amount,body.amount,inst['sale_id']))
        con.execute("INSERT INTO cash_movements(direction,category,amount,payment_method,reference_type,reference_id,description) VALUES('in','تحصيل قسط',?,?, 'installment',?,?)",(body.amount,body.payment_method,installment_id,receipt_no))
        return {"receipt_no":receipt_no,"paid_amount":paid,"status":status,"remaining":round(balance-body.amount,2)}

@app.get("/api/expenses")
def get_expenses(user_id: int=Depends(authenticated)):
    return rows("SELECT * FROM expenses ORDER BY id DESC LIMIT 500")

@app.post("/api/expenses")
def add_expense(body: ExpenseBody,user_id: int=Depends(authenticated)):
    with transaction() as con:
        cur=con.execute("INSERT INTO expenses(category,description,amount,payment_method,expense_date) VALUES(?,?,?,?,?)",tuple(body.model_dump().values()))
        con.execute("INSERT INTO cash_movements(direction,category,amount,payment_method,reference_type,reference_id,description) VALUES('out','مصروف',?,?, 'expense',?,?)",(body.amount,body.payment_method,cur.lastrowid,body.description))
        return dict(con.execute("SELECT * FROM expenses WHERE id=?",(cur.lastrowid,)).fetchone())

@app.get("/api/cash-movements")
def get_cash_movements(user_id: int=Depends(authenticated)):
    return rows("SELECT * FROM cash_movements ORDER BY id DESC LIMIT 500")

@app.get("/api/reports")
def reports(user_id: int=Depends(authenticated)):
    return {
      "sales_total": one("SELECT COALESCE(SUM(total),0) v FROM sales")["v"],
      "cash_collected": one("SELECT COALESCE(SUM(amount),0) v FROM cash_movements WHERE direction='in'")["v"],
      "cash_out": one("SELECT COALESCE(SUM(amount),0) v FROM cash_movements WHERE direction='out'")["v"],
      "gross_profit": one("SELECT COALESCE(SUM(si.line_total-si.unit_cost*si.quantity),0) v FROM sale_items si")["v"],
      "used_phones": one("SELECT COUNT(*) v FROM phones WHERE condition='used'")["v"],
      "active_contracts": one("SELECT COUNT(*) v FROM contracts WHERE status='active'")["v"],
      "overdue_amount": one("SELECT COALESCE(SUM(amount-paid_amount),0) v FROM installments WHERE due_date<date('now') AND status!='paid'")["v"]
    }

@app.get("/api/settings")
def get_settings(user_id: int=Depends(authenticated)):
    return {r['key']:r['value'] for r in rows("SELECT key,value FROM app_settings")}

@app.put("/api/settings")
def update_settings(payload: Dict[str, str],user_id: int=Depends(authenticated)):
    allowed={"shop_name","theme","currency","phone","address"}
    if set(payload)-allowed: raise HTTPException(422,"إعداد غير مسموح.")
    if payload.get('shop_name','معرض البغدادي') != 'معرض البغدادي':
        # The requested identity remains Arabic and fixed; branch/contact data may change.
        payload['shop_name']='معرض البغدادي'
    with transaction() as con:
        for key,value in payload.items(): con.execute("INSERT INTO app_settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(key,str(value)))
    return get_settings(user_id)

@app.post("/api/backup")
def create_backup(user_id: int=Depends(authenticated)):
    source=database_path(); target=data_root()/"backups"/f"نسخة_احتياطية_{datetime.now():%Y%m%d_%H%M%S}.sqlite3"
    src=sqlite3.connect(str(source)); dst=sqlite3.connect(str(target))
    try: src.backup(dst)
    finally: dst.close(); src.close()
    return {"file":target.name,"path":str(target),"size":target.stat().st_size}

@app.get("/api/users")
def get_users(user_id: int=Depends(authenticated)):
    return rows("SELECT id,full_name,username,role,active,created_at FROM users ORDER BY id")

# Frontend static files are embedded by the Windows bundle builder as a ZIP.
def create_app(bundle_zip: Optional[Path] = None) -> FastAPI:
    if bundle_zip is None:
        candidate=resource_root()/"resources"/"frontend_bundle.zip"
        bundle_zip=candidate if candidate.exists() else Path(__file__).resolve().parents[1]/"frontend"/"dist"
    if bundle_zip.is_dir():
        from fastapi.staticfiles import StaticFiles
        app.mount("/", StaticFiles(directory=str(bundle_zip),html=True), name="frontend")
    elif bundle_zip.exists():
        import zipfile, mimetypes
        archive=zipfile.ZipFile(bundle_zip)
        names=set(archive.namelist())
        @app.get("/{asset_path:path}")
        def frontend_asset(asset_path: str):
            safe=asset_path.strip("/") or "index.html"
            if safe not in names: safe="index.html"
            data=archive.read(safe)
            media=mimetypes.guess_type(safe)[0] or "application/octet-stream"
            return Response(data,media_type=media,headers={"Cache-Control":"no-store" if safe=="index.html" else "public, max-age=31536000, immutable"})
    return app

application = create_app()
