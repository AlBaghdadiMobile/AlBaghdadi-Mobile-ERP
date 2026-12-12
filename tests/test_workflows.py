from __future__ import annotations
from fastapi.testclient import TestClient
import pytest

from backend import api, db

@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test.sqlite3"
    monkeypatch.setattr(db, "database_path", lambda: db_file)
    monkeypatch.setattr(api, "database_path", lambda: db_file)
    monkeypatch.setattr(api, "data_root", lambda: tmp_path)
    api.SESSIONS.clear()
    with TestClient(api.application) as test_client:
        yield test_client


def owner(client):
    r = client.post("/api/auth/setup", json={"full_name":"مدير المعرض","username":"admin","password":"Password123!"})
    assert r.status_code == 200, r.text
    client.headers.update({"Authorization": "Bearer " + r.json()["token"]})


def test_setup_used_purchase_installment_collection(client):
    assert client.get("/api/auth/status").json()["setup_required"] is True
    owner(client)
    customer = client.post("/api/customers", json={"full_name":"أحمد علي","phone":"01000000000","national_id":"12345678901234"})
    assert customer.status_code == 200
    customer_id = customer.json()["id"]
    guarantors=[]
    for name in ("محمد ضامن","سعيد ضامن","حسن ضامن"):
        r=client.post("/api/guarantors",json={"full_name":name,"phone":"01111111111"})
        assert r.status_code==200
        guarantors.append(r.json()["id"])
    purchase=client.post("/api/used-purchases",json={
        "seller_name":"بائع مستعمل","seller_phone":"01234567890","brand":"Samsung","model":"S23",
        "imei":"356789012345678","storage":"256GB","color":"أسود","condition_grade":"جيد جداً",
        "agreed_price":9000,"paid_amount":9000,"sale_price":11500,"payment_method":"cash"
    })
    assert purchase.status_code==200, purchase.text
    phone_id=purchase.json()["phone_id"]
    assert client.get("/api/phones?status=in_stock").json()[0]["id"]==phone_id
    sale=client.post("/api/sales",json={
        "customer_id":customer_id,"sale_type":"installment","discount":0,"paid_amount":1500,
        "payment_method":"cash","months":5,"first_due_date":"2026-12-20",
        "guarantor_ids":guarantors,
        "items":[{"item_type":"phone","item_id":phone_id,"quantity":1,"unit_price":11500}]
    })
    assert sale.status_code==200, sale.text
    assert sale.json()["remaining"]==10000
    assert client.get("/api/phones?status=in_stock").json()==[]
    installments=client.get("/api/installments").json()
    assert len(installments)==5
    first=installments[0]
    receipt=client.post(f"/api/installments/{first['id']}/collect",json={"amount":500,"payment_method":"cash"})
    assert receipt.status_code==200, receipt.text
    assert receipt.json()["status"]=="partial"
    # Selling the same individual handset twice must fail.
    again=client.post("/api/sales",json={
        "customer_id":customer_id,"sale_type":"cash","paid_amount":11500,
        "items":[{"item_type":"phone","item_id":phone_id,"quantity":1,"unit_price":11500}]
    })
    assert again.status_code==409


def test_duplicate_imei_is_rejected(client):
    owner(client)
    payload={"seller_name":"بائع","brand":"Apple","model":"iPhone","imei":"123456789012345","agreed_price":1000,"paid_amount":1000,"sale_price":1500}
    a=client.post('/api/used-purchases',json=payload)
    assert a.status_code==200
    b=client.post('/api/used-purchases',json=payload)
    assert b.status_code == 409


def test_cash_sale_accessories_and_stock_guard(client):
    owner(client)
    accessory = client.post('/api/accessories', json={
        "name":"شاحن سريع","category":"شواحن","sku":"CHG-001","barcode":"622100000001",
        "quantity":5,"min_quantity":1,"cost_price":80,"sale_price":120
    })
    assert accessory.status_code == 200, accessory.text
    item_id = accessory.json()["id"]
    # Duplicate cart lines are accumulated before validating the available stock.
    over = client.post('/api/sales', json={
        "sale_type":"cash","paid_amount":720,
        "items":[
            {"item_type":"accessory","item_id":item_id,"quantity":3,"unit_price":120},
            {"item_type":"accessory","item_id":item_id,"quantity":3,"unit_price":120}
        ]
    })
    assert over.status_code == 409
    stock = client.get('/api/accessories').json()[0]["quantity"]
    assert stock == 5
    sale = client.post('/api/sales', json={
        "sale_type":"cash","paid_amount":480,
        "items":[
            {"item_type":"accessory","item_id":item_id,"quantity":2,"unit_price":120},
            {"item_type":"accessory","item_id":item_id,"quantity":2,"unit_price":120}
        ]
    })
    assert sale.status_code == 200, sale.text
    assert client.get('/api/accessories').json()[0]["quantity"] == 1
