import hashlib
import re
import os

def get_file_hashes(file_bytes):
    """
    Calculates MD5, SHA-1, and SHA-256 hashes of the file content.
    """
    return {
        "MD5": hashlib.md5(file_bytes).hexdigest(),
        "SHA-1": hashlib.sha1(file_bytes).hexdigest(),
        "SHA-256": hashlib.sha256(file_bytes).hexdigest()
    }

def detect_anomalies(filename, file_bytes):
    """
    Analyzes file for potential anomalies like extension mismatches or suspicious naming.
    """
    anomalies = []
    
    # 1. Suspicious Naming (Double Extensions)
    # Detects patterns like "image.jpg.exe" or "doc.pdf.scr"
    # Regex looks for: .[ext].(exe|scr|bat|cmd|sh|vbs|js)
    if re.search(r'\.[a-zA-Z0-9]{2,4}\.(exe|scr|bat|cmd|sh|vbs|js|dll)$', filename, re.IGNORECASE):
        anomalies.append("🚨 Double Extension Detected (Potential Masquerading)")
        
    # 2. Magic Byte Analysis (Signature Mismatch)
    # Basic signatures
    signatures = {
        "exe": (b'MZ', "Windows Executable"),
        "dll": (b'MZ', "Windows Library"),
        "jpg": (b'\xFF\xD8\xFF', "JPEG Image"),
        "jpeg": (b'\xFF\xD8\xFF', "JPEG Image"),
        "png": (b'\x89PNG\r\n\x1a\n', "PNG Image"),
        "gif": (b'GIF8', "GIF Image"),
        "pdf": (b'%PDF', "PDF Document"),
        "zip": (b'PK\x03\x04', "ZIP Archive"),
        "rar": (b'Rar!\x1a\x07', "RAR Archive"),
        "mp3": (b'ID3', "MP3 Audio")
    }
    
    ext = filename.split('.')[-1].lower() if '.' in filename else ""
    
    header_check = False
    
    # Check if known extension matches header
    if ext in signatures:
        sig, desc = signatures[ext]
        if not file_bytes.startswith(sig):
            # Try to identify what it actually is
            actual_type = "Unknown"
            for k, (s, d) in signatures.items():
                if file_bytes.startswith(s):
                    actual_type = d
                    break
            
            anomalies.append(f"⚠️ Extension Mismatch: File is named .{ext} but header is {actual_type}")
        header_check = True
        
    # Check for Executable masquerading as Document
    if not header_check:
        # If unknown extension, check if it's secretly an EXE
        if file_bytes.startswith(b'MZ'):
            anomalies.append("⚠️ executable detected with non-executable extension")
            
    return anomalies

def get_hex_preview(file_bytes, length=256):
    """
    Returns a formatted hex dump of the first 'length' bytes.
    """
    preview = file_bytes[:length]
    hex_str = preview.hex().upper()
    
    # Format: 00000000  00 00 00 00 ...  |........|
    lines = []
    stride = 16
    for i in range(0, len(preview), stride):
        chunk = preview[i:i+stride]
        
        # Hex part
        hex_line = " ".join(f"{b:02X}" for b in chunk)
        
        # ASCII part
        ascii_line = "".join((chr(b) if 32 <= b < 127 else ".") for b in chunk)
        
        # Padding
        hex_line = hex_line.ljust(stride * 3 - 1)
        
        lines.append(f"{i:08X}  {hex_line}  |{ascii_line}|")
        
    return "\n".join(lines)

def check_steganography(file_bytes, ext):
    """
    Checks for EOF injection (Trailing data).
    """
    warnings = []
    size = len(file_bytes)
    
    # JPEG EOF: FF D9
    if ext in ['jpg', 'jpeg']:
        # Find last FF D9
        # Note: Some JPEGs have thumbnails, so we look from end.
        eof_marker = b'\xFF\xD9'
        last_occurence = file_bytes.rfind(eof_marker)
        
        if last_occurence != -1:
            # Check if there is significant data after EOF (+2 for marker length)
            end_of_image = last_occurence + 2
            trailing_bytes = size - end_of_image
            
            if trailing_bytes > 128: # Threshold for harmless padding/metadata
                warnings.append(f"🕵️ Steganography Alert: {trailing_bytes} bytes detected after JPEG EOF. Potential hidden data.")
                
    # PNG IEND Chunk
    elif ext == 'png':
        iend = b'IEND'
        last_occurence = file_bytes.rfind(iend)
        if last_occurence != -1:
            # IEND chunk structure: Length(4) + IEND(4) + CRC(4) = 12 bytes
            # But the 'IEND' we found is at start of type.
            # 4 bytes len before 'IEND'. 4 bytes CRC after 'IEND'.
            # So end of file should be last_occurence + 4 (IEND) + 4 (CRC) = +8
            
            expected_end = last_occurence + 8
            trailing_bytes = size - expected_end
            
            if trailing_bytes > 128:
                warnings.append(f"🕵️ Steganography Alert: {trailing_bytes} bytes detected after PNG IEND chunk.")
                
    return warnings

from fpdf import FPDF
import tempfile

def create_pdf_report(filename, file_info):
    """
    Generates a PDF report for the analyzed file.
    """
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(200, 10, txt="Security Inspector - Forensic Report", ln=True, align='C')
    pdf.ln(10)
    
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(200, 10, txt=f"File: {filename}", ln=True)
    pdf.ln(5)
    
    pdf.set_font("Arial", size=10)
    
    def clean_text(text):
        # FPDF standard fonts only support Latin-1.
        # We replace unknown chars with '?' or strip em.
        return text.encode('latin-1', 'replace').decode('latin-1')

    for k, v in file_info.items():
        if k == "Anomalies": continue
        pdf.cell(50, 10, txt=clean_text(f"{k}:"), border=1)
        pdf.cell(140, 10, txt=clean_text(str(v)), border=1, ln=True)
        
    pdf.ln(10)
    
    pdf.set_font("Arial", 'B', 12)
    pdf.cell(200, 10, txt="Anomalies & Warnings", ln=True)
    pdf.set_font("Arial", size=10)
    
    anoms = file_info.get("Anomalies", [])
    if anoms:
        for a in anoms:
            # Strip emojis manually or just let encode replace them
            safe_a = clean_text(a)
            pdf.set_text_color(200, 0, 0)
            pdf.multi_cell(0, 10, txt=f"- {safe_a}")
            pdf.set_text_color(0, 0, 0)
    else:
        pdf.set_text_color(0, 128, 0)
        pdf.cell(0, 10, txt="No anomalies detected.", ln=True)
        pdf.set_text_color(0, 0, 0)
        
    # Return bytes using temp file (FPDF quirks)
    # output() returns string in legacy, we need bytes.
    # We'll use output to file
    
    try:
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        tmp.close()
        pdf.output(tmp.name)
        
        with open(tmp.name, "rb") as f:
            pdf_bytes = f.read()
            
        os.unlink(tmp.name)
        return pdf_bytes
    except Exception as e:
        return None

def format_size(size_bytes):
    """
    Formats bytes into KB, MB, GB with original bytes in brackets.
    Example: 2.50 MB [2621440 bytes]
    """
    if size_bytes == 0:
        return "0 B [0 bytes]"
        
    size_name = ("B", "KB", "MB", "GB", "TB")
    i = 0
    p = size_bytes
    
    while p >= 1024 and i < len(size_name) - 1:
        p /= 1024.0
        i += 1
        
    return f"{p:.2f} {size_name[i]} [{size_bytes:,} bytes]"

import math

def calculate_entropy(data):
    """
    Calculates Shannon Entropy (0-8).
    High entropy (>7.5) often indicates packed/encrypted code.
    """
    if not data:
        return 0
    
    entropy = 0
    for x in range(256):
        p_x = float(data.count(x)) / len(data)
        if p_x > 0:
            entropy += - p_x * math.log(p_x, 2)
            
    return entropy

def scan_suspicious_patterns(data):
    """
    Scans for dangerous strings inside the binary.
    """
    patterns = {
        "powershell": b"powershell",
        "cmd.exe": b"cmd.exe",
        "eval(": b"eval\(",
        "script": b"<script",
        "base64_long": b"[A-Za-z0-9+/]{50,}={0,2}", # Long base64 strings
        "ip_addr": b"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}",
        "http": b"http://"
    }
    
    warnings = []
    
    # Simple byte search is safer/faster than decoding huge binaries to str
    for name, pattern in patterns.items():
        if re.search(pattern, data, re.IGNORECASE):
            warnings.append(f"🚩 Suspicious String: Detected '{name}' pattern.")
            
    return warnings


