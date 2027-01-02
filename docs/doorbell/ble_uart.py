import bluetooth
from micropython import const

_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_GATTS_WRITE = const(3)
_IRQ_MTU_EXCHANGED = const(21)

_FLAG_READ = const(0x0002)
_FLAG_WRITE_NO_RESPONSE = const(0x0004)
_FLAG_WRITE = const(0x0008)
_FLAG_NOTIFY = const(0x0010)

_UART_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
_UART_TX = (bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E"), _FLAG_READ | _FLAG_NOTIFY)
_UART_RX = (bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E"), _FLAG_WRITE | _FLAG_WRITE_NO_RESPONSE)
_UART_SERVICE = (_UART_UUID, (_UART_TX, _UART_RX))


class BLEUART:
    def __init__(self, name="StickS3-BLE", on_rx=None, rx_buf_size=256):
        self._on_rx = on_rx
        self._rx_buffer = bytearray()
        self._connections = set()
        self._mtus = {}

        self._ble = bluetooth.BLE()
        self._ble.active(False)
        self._ble.active(True)
        self._ble.config(mtu=256)
        self._ble.config(gap_name=name, bond=False, mitm=False, io=0)
        self._ble.irq(self._irq)

        ((self._handle_tx, self._handle_rx),) = self._ble.gatts_register_services((_UART_SERVICE,))
        self._ble.gatts_set_buffer(self._handle_rx, rx_buf_size, False)

        self._adv = self._build_payload(name=name)
        self._resp = self._build_payload(services=[_UART_UUID])
        self._advertise()

    def _build_payload(self, name=None, services=None):
        p = bytearray()
        if name:
            p += b"\x02\x01\x06" + bytes((len(name) + 1, 0x09)) + name.encode()
        if services:
            for u in services:
                b = bytes(u)
                p += bytes((len(b) + 1, 0x07 if len(b) == 16 else 0x03)) + b
        return p

    def _irq(self, event, data):
        if event == _IRQ_CENTRAL_CONNECT:
            self._connections.add(data[0])
            self._mtus[data[0]] = 23
        elif event == _IRQ_CENTRAL_DISCONNECT:
            self._connections.discard(data[0])
            self._mtus.pop(data[0], None)
            self._advertise()
        elif event == _IRQ_MTU_EXCHANGED:
            conn_handle, mtu = data
            self._mtus[conn_handle] = mtu
        elif event == _IRQ_GATTS_WRITE and data[1] == self._handle_rx:
            raw = self._ble.gatts_read(self._handle_rx)
            if self._on_rx:
                self._on_rx(raw.decode("utf-8", "ignore"))
            else:
                self._rx_buffer.extend(raw)

    def _advertise(self, interval_us=250_000):
        self._ble.gap_advertise(interval_us, adv_data=self._adv, resp_data=self._resp)

    def is_connected(self):
        return len(self._connections) > 0

    def send(self, data):
        if not self._connections:
            return False
        payload = data.encode("utf-8") if isinstance(data, str) else data
        for conn in self._connections:
            chunk_size = max(1, self._mtus.get(conn, 23) - 3)
            for offset in range(0, len(payload), chunk_size):
                self._ble.gatts_notify(
                    conn, self._handle_tx, payload[offset : offset + chunk_size]
                )
        return True

    def read(self):
        if not self._rx_buffer:
            return None
        msg = self._rx_buffer.decode("utf-8", "ignore")
        self._rx_buffer[:] = b""
        return msg

    def close(self):
        for conn in list(self._connections):
            self._ble.gap_disconnect(conn)
        self._ble.active(False)
