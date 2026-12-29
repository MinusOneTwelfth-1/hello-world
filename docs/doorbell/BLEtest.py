psbTest="hello psb"

import bluetooth, time
from machine import Pin
from micropython import const

_IRQ_CENTRAL_CONNECT = const(1)
_IRQ_CENTRAL_DISCONNECT = const(2)
_IRQ_GATTS_WRITE = const(3)
_UART_UUID = bluetooth.UUID("6E400001-B5A3-F393-E0A9-E50E24DCCA9E")
_UART_TX = (bluetooth.UUID("6E400003-B5A3-F393-E0A9-E50E24DCCA9E"), const(0x0012))
_UART_RX = (bluetooth.UUID("6E400002-B5A3-F393-E0A9-E50E24DCCA9E"), const(0x000C))
_UART_SERVICE = (_UART_UUID, (_UART_TX, _UART_RX))

class BLEUART:
    def __init__(self, name="StickS3-BLE"):
        self._ble = bluetooth.BLE()
        self._ble.active(False)
        self._ble.active(True)
        self._ble.irq(self._irq)
        ((self._handle_tx, self._handle_rx),) = self._ble.gatts_register_services((_UART_SERVICE,))
        self._connections = set()
        self._adv = self._build(name=name)
        self._resp = self._build(services=[_UART_UUID])
        self._advertise()
    def _build(self, name=None, services=None):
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
            print(">>> Connected:", data[0])
        elif event == _IRQ_CENTRAL_DISCONNECT:
            self._connections.discard(data[0])
            print(">>> Disconnected")
            self._advertise()
        elif event == _IRQ_GATTS_WRITE and data[1] == self._handle_rx:
            print("From browser:", self._ble.gatts_read(self._handle_rx).decode("utf-8", "ignore"))
    def send(self, text):
        for c in self._connections:
            self._ble.gatts_notify(c, self._handle_tx, text.encode())
    def _advertise(self):
        self._ble.gap_advertise(100_000, adv_data=self._adv, resp_data=self._resp)

uart = BLEUART("StickS3-BLE")
