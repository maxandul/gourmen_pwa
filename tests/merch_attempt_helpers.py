"""Obtain a real signed attempt from the authenticated form GET."""
import re


def with_attempt(client, data):
    response = client.get('/member/merch/order')
    assert response.status_code == 200
    token = re.search(r'name="order_attempt" value="([^"]+)"', response.text)[1]
    return dict(data, order_attempt=token)
