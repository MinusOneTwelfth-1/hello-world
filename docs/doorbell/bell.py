import M5
import array
import time
import math
import ble_uart
from ble_uart import BLEUART
from M5 import Power
import json
from M5 import Display


M5.begin()
M5.Speaker.end()
M5.Mic.begin()
time.sleep_ms(300)  # Let ES8311 analog bias and clocks settle once

fs1 = 614.8              # lower warble frequency
fs2 = 752.3              # upper warble frequency
fn1 = 500              # lower background frequency
fn2 = (fs1 + fs2) / 2   # middle background frequency
fn3 = 820               # upper background frequency

def handle_rx(msg):
    print("Received from browser:", msg)
    bx=record_pcm16(62, 8000)
    scope(bx, 90, 25, True, 1) 
    js={"Batt": M5.Power.getBatteryLevel()}
    js["Sig"] = [0, 0]
    js["Sig"][0] = goertzel(bx,  N_samplesToInclude=len(bx)-1, N_startingFrom=1, targetFreqHz=fs1, sampRate=8000)
    js["Sig"][1] = goertzel(bx,  N_samplesToInclude=len(bx)-1, N_startingFrom=1, targetFreqHz=fs2, sampRate=8000)
    js["Noise"] = [0, 0,0]

    js["Noise"][0] = goertzel(bx,  N_samplesToInclude=len(bx)-1, N_startingFrom=1, targetFreqHz=fn1, sampRate=8000)
    js["Noise"][1] = goertzel(bx,  N_samplesToInclude=len(bx)-1, N_startingFrom=1, targetFreqHz=fn2, sampRate=8000)
    js["Noise"][2] = goertzel(bx,  N_samplesToInclude=len(bx)-1, N_startingFrom=1, targetFreqHz=fn3, sampRate=8000)
    js["RMS"] = RMS(bx)
    # js["Dummy"]= 1.23
    chg=M5.Power.isCharging()
    js["Charging"] = chg
    chsym = "+" if chg else " "

    
    print(f"Batt: {M5.Power.getBatteryLevel()}%")
    print(js) # will this work? print(js) works in micropython, but not in browser console
    # how to package js for uart?
    js_str =  (json.dumps(js) + "\n").encode("utf-8")
    uart.send(js_str)  # Send the string representation of the dictionary over UART

    btl = M5.Power.getBatteryLevel()
    val = float(btl)        
    if btl < 45:
        M5.Power.setBatteryCharge(True)  # turn on charging
    if btl > 75:
        M5.Power.setBatteryCharge(False)  # turn off charging
    Display.setFont(M5.Lcd.FONTS.DejaVu18)
    Display.drawString(f"{btl} {chsym}   ", 2, 2)

uart = BLEUART("StickS3-BLE",on_rx = handle_rx)
print("BLE UART initialized. Waiting for connection...")

def record_pcm16(time_ms, rate=8000):
    redDot(True)  # Indicate recording is in progress
    num_samples = int(rate * (time_ms / 1000.0))
    # 'h' = signed 16-bit integer (-32768 to 32767), 2 bytes per sample
    buf = array.array('h', (0 for _ in range(num_samples)))
    
    if not M5.Mic.isEnabled():
        M5.Speaker.end()
        M5.Mic.begin()
        time.sleep_ms(300)
        
    M5.Mic.record(buf, rate, False)
    while M5.Mic.isRecording():
        time.sleep_ms(5)
        
    redDot(False)  # Indicate recording is complete
    return buf


def scope(buffer, N_samples, N_start=0, auto_scale=True, rotation=1):
    # Rotate display: 1 or 3 = landscape (240x135), 0 or 2 = portrait (135x240)
    M5.Lcd.setRotation(rotation)

    # Clamp start index and available sample count safely
    start = max(0, min(N_start, len(buffer)))
    n = min(N_samples, len(buffer) - start)
    if n < 2:
        return

    w = M5.Lcd.width()
    h = M5.Lcd.height()
    mid_y = h // 2

    if auto_scale:
        peak = 1
        for i in range(start, start + n):
            v = abs(buffer[i])
            if v > peak:
                peak = v
    else:
        peak = 32768

    scale = (mid_y - 4) / peak

    # Clear screen and draw center zero-reference line
    M5.Lcd.fillScreen(0x000000)
    M5.Lcd.drawLine(0, mid_y, w - 1, mid_y, 0x333333)

    prev_x = 0
    prev_y = mid_y - int(buffer[start] * scale)

    for x in range(1, w):
        idx = start + (x * (n - 1)) // (w - 1)
        y = mid_y - int(buffer[idx] * scale)
        if y < 0:
            y = 0
        elif y >= h:
            y = h - 1
        M5.Lcd.drawLine(prev_x, prev_y, x, y, 0x00FF00)
        prev_x = x
        prev_y = y

    M5.Lcd.setCursor(4, 4)
    M5.Lcd.setTextColor(0xFFFFFF, 0x000000)
    # M5.Lcd.print(f"[{start}:{start + n}] Peak:{peak}")


def RMS(buffer):
    n = len(buffer)
    if n == 0:
        return 0.0

    total = 0.0
    for sample in buffer:
        total += sample
    mean = total / n

    squared_sum = 0.0
    for sample in buffer:
        centered_sample = sample - mean
        squared_sum += centered_sample * centered_sample
    return math.sqrt(squared_sum / n)



def goertzel(buffer, N_samplesToInclude, N_startingFrom=0, targetFreqHz=621, sampRate=8000):
    # Clamp start and sample count safely to buffer bounds
    start = max(0, min(N_startingFrom, len(buffer)))
    n = min(N_samplesToInclude, len(buffer) - start)
    if n <= 0:
        return 0.0

    # Precompute Goertzel feedback coefficient (exact frequency, no bin rounding)
    omega = (2.0 * math.pi * targetFreqHz) / sampRate
    coeff = 2.0 * math.cos(omega)

    s1 = 0.0
    s2 = 0.0

    # Core second-order IIR recurrence across the window
    for i in range(start, start + n):
        s0 = buffer[i] + coeff * s1 - s2
        s2 = s1
        s1 = s0

    # Compute squared magnitude and normalize by N so result is independent of block length
    power = (s1 * s1) + (s2 * s2) - (coeff * s1 * s2)
    if power < 0.0:
        power = 0.0

    # Normalized single-sided peak amplitude estimate (2 / N * sqrt(power))
    magnitude = (2.0 * math.sqrt(power)) / n
    return magnitude


def letsDoIt(time_ms=250, N_samples=100, N_start=25, targetFreqHz=621, sampRate=8000):
    # Record 1 second of audio at 8 kHz sample rate
    buf = record_pcm16(time_ms, rate=sampRate)  # Record {time_ms} ms of audio

    # Display the waveform on the LCD
    scope(buf, N_samples=N_samples, N_start=N_start, auto_scale=True, rotation=1)

    # Analyze the signal for a specific frequency (e.g., 621 Hz)
    magnitude = goertzel(buf,  N_samplesToInclude=N_samples, N_startingFrom=N_start, targetFreqHz=targetFreqHz, sampRate=sampRate)

    # Print the detected magnitude to the console
    print(f"Detected magnitude at {targetFreqHz} Hz: {magnitude:.4f}")




def redDot(on=True):
    # Top-right corner position (adjust x, y if using portrait rotation)
    x = M5.Lcd.width() - 12
    y = 12
    r = 6
    color = 0xFF0000 if on else 0x000000
    M5.Lcd.fillCircle(x, y, r, color)
