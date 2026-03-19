import cv2
import streamlit as st
from ultralytics import YOLO
import serial
import serial.tools.list_ports
import time

# ==========================================
# 1. PAGE CONFIGURATION & SESSION STATE
# ==========================================
st.set_page_config(
    page_title="AI Posture Monitor",
    page_icon="🖥️",
    layout="wide",
    initial_sidebar_state="expanded"
)

if "camera_running" not in st.session_state:
    st.session_state.camera_running = False
if "ser" not in st.session_state:
    st.session_state.ser = None
if "last_cmd" not in st.session_state:
    st.session_state.last_cmd = None

# ==========================================
# 2. MODEL LOADING
# ==========================================
@st.cache_resource(show_spinner="Loading AI Model...")
def load_model():
    return YOLO("best.pt") 

model = load_model()

# ==========================================
# 3. AUTO-DETECT YOLOBIT
# ==========================================
def find_yolobit():
    ports = serial.tools.list_ports.comports()
    for port in ports:
        if "usbmodem" in port.device.lower() or "usbserial" in port.device.lower():
            return port.device
    for port in ports:
        desc = (port.description or "").lower()
        if any(kw in desc for kw in ["usb", "uart", "esp32", "serial"]):
            return port.device
    if ports:
        return ports[0].device
    return None

def connect_serial(port):
    try:
        if st.session_state.ser and st.session_state.ser.is_open:
            st.session_state.ser.close()
            time.sleep(0.5)
        ser = serial.Serial(port, 115200, timeout=1)
        time.sleep(2)
        ser.reset_input_buffer()
        st.session_state.ser = ser
        return True
    except Exception:
        st.session_state.ser = None
        return False

# ==========================================
# 4. SIDEBAR
# ==========================================
with st.sidebar:
    st.title("⚙️ Control Panel")
    
    st.subheader("Display Settings")
    show_confidence = st.checkbox("Show Confidence Score (%)", value=True)
    
    st.markdown("---")
    st.subheader("Camera Controls")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("▶️ Start", use_container_width=True, type="primary"):
            st.session_state.camera_running = True
            st.rerun()
    with col2:
        if st.button("⏹️ Stop", use_container_width=True, type="secondary"):
            st.session_state.camera_running = False
            st.rerun()
            
    st.markdown("---")
    st.subheader("🔌 Hardware Connection")
    
    detected_port = find_yolobit()
    com_port = st.text_input("COM Port", value=detected_port or "", placeholder="/dev/cu.usbmodem2101")
    
    if st.session_state.ser and st.session_state.ser.is_open:
        st.success(f"✅ Connected to {st.session_state.ser.port}")
    else:
        st.warning("⚠️ Not connected")
    
    if st.button("Connect Hardware", use_container_width=True):
        if com_port:
            if connect_serial(com_port):
                st.success(f"✅ Connected to {com_port}")
                st.rerun()
            else:
                st.error("❌ Failed! Close PlatformIO Serial Monitor first.")
        else:
            st.error("❌ No serial port found.")

    if st.session_state.ser is None and detected_port:
        if connect_serial(detected_port):
            st.rerun()

    st.markdown("---")
    st.info("💡 Close PlatformIO Serial Monitor before connecting here.")

# ==========================================
# 5. MAIN AREA
# ==========================================
st.title("🖥️ AI Workspace Posture Monitor")
st.markdown("Real-time posture classification system.")

alert_placeholder = st.empty()
frame_placeholder = st.empty()

# ==========================================
# 6. CAMERA LOOP
# ==========================================
if st.session_state.camera_running:
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    
    if not cap.isOpened():
        st.error("❌ Could not access webcam.")
        st.session_state.camera_running = False
    
    while st.session_state.camera_running:
        success, frame = cap.read()
        if not success:
            alert_placeholder.error("❌ Failed to read frame.")
            break
            
        results = model.predict(frame, verbose=False)
        
        final_class = "empty"
        confidence = 0.0
        border_color = None
        
        if len(results) > 0 and results[0].probs is not None:
            probs = results[0].probs
            class_id = int(probs.top1)
            raw_class_name = results[0].names[class_id] 
            confidence = float(probs.top1conf.item())
            
            if raw_class_name == 'sitting_bad':
                if confidence >= 0.85: 
                    final_class = 'sitting_bad'
                    border_color = (0, 0, 255)
                else:
                    final_class = 'sitting_good' 
                    border_color = (0, 255, 0)
            elif raw_class_name == 'sitting_good':
                final_class = 'sitting_good'
                border_color = (0, 255, 0)
            else:
                final_class = 'empty'

        # ==========================================
        # 7. SEND COMMAND TO YOLOBIT
        # ==========================================
        if final_class == 'sitting_bad':
            new_cmd = b'1'
        elif final_class == 'sitting_good':
            new_cmd = b'0'
        else:
            new_cmd = b'2'
        
        if st.session_state.ser and st.session_state.ser.is_open:
            try:
                if new_cmd != st.session_state.last_cmd:
                    st.session_state.ser.write(new_cmd)
                    st.session_state.last_cmd = new_cmd
            except Exception:
                st.session_state.ser = None
                st.session_state.last_cmd = None

        # --- DRAWING ---
        if final_class != 'empty':
            cv2.rectangle(frame, (0, 0), (frame.shape[1], frame.shape[0]), border_color, 15)
            box_height = 80 if show_confidence else 55
            cv2.rectangle(frame, (10, 10), (380, box_height), border_color, -1)
            display_status = final_class.replace("_", " ").upper()
            cv2.putText(frame, f"STATUS: {display_status}", (20, 40), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
            if show_confidence:
                cv2.putText(frame, f"CONF: {confidence*100:.1f}%", (20, 70), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)

        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame_placeholder.image(frame_rgb, channels="RGB", use_container_width=True)
        
        if final_class == 'sitting_bad':
            alert_placeholder.error("⚠️ **WARNING:** POOR POSTURE DETECTED! Please sit up straight.")
        elif final_class == 'sitting_good':
            alert_placeholder.success("✅ **GOOD:** Posture is correct. Keep it up!")
        else:
            alert_placeholder.empty()
            
    if cap is not None:
        cap.release()
else:
    frame_placeholder.info("⏸️ Camera stopped. Click 'Start' to begin monitoring.")
