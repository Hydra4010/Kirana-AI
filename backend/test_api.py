import urllib.request
import json

base = 'http://localhost:8000/api/v1'

# 1. Test root
req = urllib.request.urlopen(base.replace('/api/v1',''))
print('ROOT:', json.loads(req.read())['message'])

# 2. Login
data = json.dumps({'email': 'demo@kiranaai.com', 'password': 'demo123'}).encode()
req = urllib.request.Request(base+'/auth/login', data=data, headers={'Content-Type':'application/json'}, method='POST')
resp = urllib.request.urlopen(req)
login_data = json.loads(resp.read())
token = login_data['access_token']
print('LOGIN: OK, token starts with', token[:20]+'...')
headers = {'Content-Type':'application/json', 'Authorization': 'Bearer '+token}

# 3. Get products
req = urllib.request.Request(base+'/products', headers=headers)
resp = urllib.request.urlopen(req)
products = json.loads(resp.read())
print('PRODUCTS:', products['total'], 'products found')

# 4. Get dashboard stats
req = urllib.request.Request(base+'/dashboard/stats', headers=headers)
resp = urllib.request.urlopen(req)
stats = json.loads(resp.read())['stats']
print('DASHBOARD: total_products=%d, low_stock=%d' % (stats['total_products'], stats['low_stock_count']))

# 5. Get inventory
req = urllib.request.Request(base+'/inventory', headers=headers)
resp = urllib.request.urlopen(req)
inv = json.loads(resp.read())
print('INVENTORY: total=%d, low=%d, out=%d' % (inv['summary']['total_products'], inv['summary']['low_stock'], inv['summary']['out_of_stock']))

# 6. Generate forecasts
req = urllib.request.Request(base+'/forecasts/generate?send_alerts=false', headers=headers, method='POST')
resp = urllib.request.urlopen(req)
fc = json.loads(resp.read())
print('FORECASTS: products=%d, alerts=%d' % (fc['total_products'], fc['alerts_triggered']))

# 7. Get purchase orders
req = urllib.request.Request(base+'/purchase-orders', headers=headers)
resp = urllib.request.urlopen(req)
orders = json.loads(resp.read())
print('ORDERS: total=%d' % orders['total'])

# 8. Test sales recording
sale_data = json.dumps({'date': '2026-06-24', 'sales': [{'product_id': products['products'][0]['id'], 'quantity_sold': 3}]}).encode()
req = urllib.request.Request(base+'/sales', data=sale_data, headers=headers, method='POST')
resp = urllib.request.urlopen(req)
sale_resp = json.loads(resp.read())
print('SALES: recorded=%d sale(s)' % sale_resp['records_saved'])

# 9. Test WhatsApp demo
wa_url = base + '/whatsapp/demo/send-alert?product_id=' + products['products'][0]['id']
req = urllib.request.Request(wa_url, headers=headers, method='POST')
resp = urllib.request.urlopen(req)
wa_resp = json.loads(resp.read())
print('WHATSAPP DEMO: po_number=%s' % wa_resp.get('po_number', 'N/A'))

print()
print('=== ALL API TESTS PASSED ===')
