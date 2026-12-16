from patera import HttpStatus


async def test_products(client):
    listed = await client.get("/api/products", params={"max_price": 50, "in_stock": 1})
    assert listed.status_code == HttpStatus.OK
    assert [item["name"] for item in listed.json()["items"]] == ["Reading lamp"]

    data = {"name": "Chair", "category": "furniture", "price": 80}
    created = await client.post("/api/products", json=data)
    assert created.status_code == HttpStatus.CREATED
    url = f"/api/products/{created.json()['id']}"
    replaced = await client.put(url, json={**data, "price": 75})
    assert replaced.json()["price"] == 75
    stocked = await client.patch(f"{url}/stock", json={"change": 3})
    assert stocked.json()["stock"] == 3
    refused = await client.patch(f"{url}/stock", json={"change": -4})
    assert refused.status_code == HttpStatus.CONFLICT
    image = await client.post(
        f"{url}/image",
        data={"alt_text": "A chair"},
        files={"image": ("chair.png", b"png", "image/png")},
    )
    assert image.status_code == HttpStatus.OK, image.text
    assert image.json()["image_name"] == "chair.png"
    assert (await client.delete(url)).status_code == HttpStatus.NO_CONTENT
    assert (await client.get(url)).status_code == HttpStatus.NOT_FOUND

    invalid = await client.post("/api/products", json={**data, "price": 0})
    assert invalid.status_code == HttpStatus.UNPROCESSABLE_ENTITY


async def test_customers(client):
    customer = (await client.get("/api/customers/1")).json()
    again = await client.post("/api/customers", json=customer)
    assert again.status_code == HttpStatus.CONFLICT
    moved = {**customer, "address": {**customer["address"], "city": "Maribor"}}
    replaced = await client.put("/api/customers/1", json=moved)
    assert replaced.json()["address"]["city"] == "Maribor"


async def test_orders(client):
    order = {"customer_id": 1, "lines": [{"product_id": 1, "quantity": 2}]}
    headers = {"Idempotency-Key": "abc"}
    first = await client.post("/api/orders", json=order, headers=headers)
    assert first.status_code == HttpStatus.CREATED
    assert first.json()["total"] == 578
    second = await client.post("/api/orders", json=order, headers=headers)
    assert second.json()["id"] == first.json()["id"]
    assert (await client.get("/api/products/1")).json()["stock"] == 6

    order["lines"].append({"product_id": 3})
    refused = await client.post("/api/orders", json=order)
    assert refused.status_code == HttpStatus.CONFLICT
    assert (await client.get("/api/products/1")).json()["stock"] == 6

    url = f"/api/orders/{first.json()['id']}/status"
    shipped = await client.patch(url, json={"status": "shipped"})
    assert shipped.status_code == HttpStatus.CONFLICT
    paid = await client.patch(url, json={"status": "paid"})
    assert paid.json()["status"] == "paid"
    found = await client.get("/api/orders", params={"status": "paid"})
    assert [row["id"] for row in found.json()] == [first.json()["id"]]


async def test_feedback_is_a_form(client):
    sent = await client.post("/api/feedback", data={"rating": 5, "message": "Good"})
    assert sent.status_code == HttpStatus.CREATED, sent.text
    wrong = await client.post("/api/feedback", json={"rating": 5, "message": "Good"})
    assert wrong.status_code == HttpStatus.UNSUPPORTED_MEDIA_TYPE


async def test_every_operation_is_documented_in_a_group(client):
    document = (await client.get("/openapi/specs.json")).json()
    operations = [item for path in document["paths"].values() for item in path.values()]
    assert {tag for item in operations for tag in item["tags"]} == {
        "Products",
        "Customers",
        "Orders",
        "Feedback",
        "Health",
    }
    assert all(item["summary"] for item in operations)
