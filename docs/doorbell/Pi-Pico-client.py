import bluetooth
import time
from micropython import const

# Standard Nordic UART Service (NUS) UUIDs
_UART_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
_UART_RX_UUID = bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E")  # Write to peripheral
_UART_TX_UUID = bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E")  # Notify from peripheral

# BLE IRQ Event Constants
_IRQ_SCAN_RESULT = const(5)
_IRQ_SCAN_DONE = const(6)
_IRQ_PERIPHERAL_CONNECT = const(7)
_IRQ_PERIPHERAL_DISCONNECT = const(8)
_IRQ_GATTC_SERVICE_RESULT = const(9)
_IRQ_GATTC_SERVICE_DONE = const(10)
_IRQ_GATTC_CHARACTERISTIC_RESULT = const(11)
_IRQ_GATTC_CHARACTERISTIC_DONE = const(12)
_IRQ_GATTC_WRITE_DONE = const(17)
_IRQ_GATTC_NOTIFY = const(18)

def decode_name(adv_data):
    i = 0
    while i + 1 < len(adv_data):
        length = adv_data[i]
        if length == 0:
            break
        ad_type = adv_data[i + 1]
        if ad_type in (0x08, 0x09):  # Shortened or Complete Local Name
            return bytes(adv_data[i + 2 : i + 1 + length]).decode("utf-8", "ignore")
        i += 1 + length
    return ""

class BLEUartClient:
    def __init__(self, target_name="M5StickS3"):
        self.ble = bluetooth.BLE()
        self.ble.active(True)
        self.ble.irq(self._irq)
        self.target_name = target_name
        self.reset_state()

    def reset_state(self):
        self.target_addr_type = None
        self.target_addr = None
        self.conn_handle = None
        self.start_handle = None
        self.end_handle = None
        self.tx_handle = None
        self.rx_handle = None
        self.scan_done = False
        self.services_done = False
        self.chars_done = False
        self.last_rx = b""

    def _irq(self, event, data):
        if event == _IRQ_SCAN_RESULT:
            addr_type, addr, adv_type, rssi, adv_data = data
            name = decode_name(adv_data)
            if name == self.target_name and self.target_addr is None:
                print(f"[BLE] Found {name} (RSSI {rssi})")
                self.target_addr_type = addr_type
                self.target_addr = bytes(addr)
                self.ble.gap_scan(None)  # Stop scan early

        elif event == _IRQ_SCAN_DONE:
            self.scan_done = True

        elif event == _IRQ_PERIPHERAL_CONNECT:
            conn_handle, addr_type, addr = data
            self.conn_handle = conn_handle
            print(f"[BLE] Connected (handle={conn_handle})")

        elif event == _IRQ_PERIPHERAL_DISCONNECT:
            conn_handle, addr_type, addr = data
            print(f"[BLE] Disconnected (handle={conn_handle})")
            self.conn_handle = None

        elif event == _IRQ_GATTC_SERVICE_RESULT:
            conn_handle, start_handle, end_handle, uuid = data
            if uuid == _UART_UUID:
                self.start_handle = start_handle
                self.end_handle = end_handle

        elif event == _IRQ_GATTC_SERVICE_DONE:
            self.services_done = True

        elif event == _IRQ_GATTC_CHARACTERISTIC_RESULT:
            conn_handle, def_handle, value_handle, properties, uuid = data
            if uuid == _UART_RX_UUID:
                self.rx_handle = value_handle
            elif uuid == _UART_TX_UUID:
                self.tx_handle = value_handle

        elif event == _IRQ_GATTC_CHARACTERISTIC_DONE:
            self.chars_done = True

        elif event == _IRQ_GATTC_NOTIFY:
            conn_handle, value_handle, notify_data = data
            self.last_rx = bytes(notify_data)
            print(f"\n[RX from M5StickS3]: {self.last_rx}")

    def connect(self, scan_ms=5000):
        self.reset_state()
        print(f"[BLE] Scanning for '{self.target_name}'...")
        self.ble.gap_scan(scan_ms, 30000, 30000, True)
        while not self.scan_done:
            time.sleep_ms(50)

        if self.target_addr is None:
            print(f"[BLE] '{self.target_name}' not found.")
            return False

        self.ble.gap_connect(self.target_addr_type, self.target_addr)
        t0 = time.ticks_ms()
        while self.conn_handle is None:
            if time.ticks_diff(time.ticks_ms(), t0) > 5000:
                print("[BLE] Connection timeout.")
                return False
            time.sleep_ms(50)

        # Discover UART service & characteristics
        self.ble.gattc_discover_services(self.conn_handle)
        while not self.services_done:
            time.sleep_ms(50)

        if self.start_handle is None:
            print("[BLE] UART service not found on peripheral.")
            return False

        self.ble.gattc_discover_characteristics(
            self.conn_handle, self.start_handle, self.end_handle
        )
        while not self.chars_done:
            time.sleep_ms(50)

        # Enable notifications on TX characteristic (CCCD is usually tx_handle + 1)
        if self.tx_handle is not None:
            self.ble.gattc_write(self.conn_handle, self.tx_handle + 1, b"\x01\x00", 1)
            time.sleep_ms(100)

        print(f"[BLE] Ready! rx_handle={self.rx_handle}, tx_handle={self.tx_handle}")
        return True

    def send(self, msg):
        if self.conn_handle is None or self.rx_handle is None:
            print("[BLE] Not connected.")
            return
        if isinstance(msg, str):
            msg = msg.encode("utf-8")
        # mode=1 requests write-with-response (use mode=0 for write-without-response)
        self.ble.gattc_write(self.conn_handle, self.rx_handle, msg, 1)

    def disconnect(self):
        if self.conn_handle is not None:
            self.ble.gap_disconnect(self.conn_handle)

# Initialize and connect, then exit cleanly to REPL
client = BLEUartClient("M5StickS3")
# client.connect()
