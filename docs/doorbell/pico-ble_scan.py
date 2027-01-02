import bluetooth
import time
from micropython import const

_IRQ_SCAN_RESULT = const(5)
_IRQ_SCAN_DONE = const(6)

# Helper to extract the device name from raw advertising bytes
def decode_name(payload):
    i = 0
    while i + 1 < len(payload):
        length = payload[i]
        if length == 0:
            break
        ad_type = payload[i + 1]
        # 0x08 = Shortened Local Name, 0x09 = Complete Local Name
        if ad_type in (0x08, 0x09):
            return bytes(payload[i + 2 : i + 1 + length]).decode("utf-8", "ignore")
        i += 1 + length
    return ""

seen = {}
scanning = True

def bt_irq(event, data):
    global scanning
    if event == _IRQ_SCAN_RESULT:
        addr_type, addr, adv_type, rssi, adv_data = data
        mac = ":".join(f"{b:02X}" for b in addr)
        name = decode_name(adv_data)
        
        # Keep the non-empty name if a device sends a separate scan response
        if mac not in seen or (name and not seen[mac][0]):
            seen[mac] = (name, rssi, addr_type)
            
    elif event == _IRQ_SCAN_DONE:
        scanning = False

ble = bluetooth.BLE()
ble.active(True)
ble.irq(bt_irq)

print("Scanning for 5 seconds...")
# duration_ms=5000, interval_us=30000, window_us=30000, active=True (requests scan responses for names)
ble.gap_scan(5000, 30000, 30000, True)

while scanning:
    time.sleep_ms(100)

print(f"\nFound {len(seen)} devices:")
for mac, (name, rssi, addr_type) in seen.items():
    label = name if name else "<Unnamed>"
    print(f"  {mac} | RSSI: {rssi} dBm | {label}")
