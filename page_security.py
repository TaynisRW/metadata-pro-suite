import streamlit as st
import pandas as pd
from security_utils import get_file_hashes, detect_anomalies, get_hex_preview, check_steganography, create_pdf_report, format_size, calculate_entropy, scan_suspicious_patterns, calculate_entropy, scan_suspicious_patterns
import os

def run_security_inspector():
    st.header("🛡️ Security Inspector & Malware Analysis")
    st.markdown("Analyze file signatures, headers, and potential anomalies. Compare two files to detect malicious modifications.")
    
    # ... (Intro skipped for brevity in replace, but keeping imports correct is key)
    # Actually I need to replace the import line separately or include enough context. 
    # I will replace the top imports and then the processing function part.
    # Wait, replace_file_content must match exactly.
    # I will do 2 replaces. One for import (if needed), one for logic.
    # The previous replace showed lines 1-6. 
    
    # ... logic ...
    
    # Let's target the logic inside process_file_ui directly.
    # Lines ~77.
    
    # I realized I need to update the import line at the top first or I will fail.
    # But I can't do multiple discontinuous edits.
    # I will use multi_replace.
    pass

# Redoing as multi_replace to handle import and logic safely.


def run_security_inspector():
    st.header("🛡️ Security Inspector & Malware Analysis")
    st.markdown("Analyze file signatures, headers, and potential anomalies. Compare two files to detect malicious modifications.")
    
    with st.expander("⚠️ Limitations & Recommendations (Read First)", expanded=False):
        use_spanish = st.toggle("🇪🇸 Español / 🇺🇸 English", value=False)
        
        if use_spanish:
            st.markdown("""
            **Esta herramienta es un Analizador Forense Estático, NO un Antivirus.**
            
            **✅ Lo que SÍ detecta:**
            *   **Suplantación**: Archivos que fingen ser otra cosa (ej. un EXE renombrado a PDF).
            *   **Problemas de Integridad**: Cualquier modificación en el contenido (vía comparación de Hash).
            *   **Anomalías de Estructura**: Datos ocultos al final del archivo (Esteganografía).
            *   **Entropía**: Mide el caos de los datos. >7.5 indica código empaquetado/encriptado (común en malware).
            *   **Patrones Sospechosos**: Busca textos peligrosos como `cmd.exe`, `powershell`, o IPs ocultas.
            *   **Rastreo OSINT**: Enlaces directos para verificar el archivo en VirusTotal o buscar la imagen en Google Lens.

            **❌ Lo que NO detecta:**
            *   **Firmas de Virus**: No escanea contra una base de datos de malware conocido.
            *   **Comportamiento**: No ejecuta el archivo.

            **🛡️ Recomendaciones:**
            1.  **Nunca abras** un archivo marcado como "Extension Mismatch".
            2.  **Verifica los Hashes** en VirusTotal.
            """)
        else:
            st.markdown("""
            **This tool is a Static Forensic Analyzer, NOT an Antivirus.**
            
            **✅ What it detects:**
            *   **Masquerading**: Files pretending to be something else (e.g., an EXE renamed to PDF).
            *   **Integrity Issues**: Any modification to the file content (via Hash Comparison).
            *   **Structural Anomalies**: Hidden data at end of file (Steganography).
            *   **Entropy**: Measures data chaos. >7.5 indicates packed/encrypted code (common in malware).
            *   **Suspicious Patterns**: Scans for dangerous strings like `cmd.exe`, `powershell`, or hidden IPs.
            *   **OSINT Trace**: Direct links to check file in VirusTotal or search image on Google Lens.

            **❌ What it does NOT detect:**
            *   **Virus Signatures**: It does not scan against a database of known malware.
            *   **Behavior**: It does not execute the file.

            **🛡️ Recommendations:**
            1.  **Never open** a file marked as "Extension Mismatch".
            2.  **Verify Hashes** on VirusTotal.
            """)
    
    col1, col2 = st.columns(2)
    
    file_a = None
    file_b = None
    info_a = {}
    info_b = {}
    
    def process_file_ui(key, label):
        st.subheader(label)
        up = st.file_uploader(f"Upload {label}", key=key)
        info = {}
        data_bytes = None
        
        if up:
            data_bytes = up.read()
            hashes = get_file_hashes(data_bytes)
            anoms = detect_anomalies(up.name, data_bytes)
            
            # Steganography Check
            ext = up.name.split('.')[-1].lower() if '.' in up.name else ""
            steg_warns = check_steganography(data_bytes, ext)
            anoms.extend(steg_warns)
            
            # Forensic Filters
            entropy = calculate_entropy(data_bytes)
            suspicious_strings = scan_suspicious_patterns(data_bytes)
            anoms.extend(suspicious_strings)
            
            ent_label = f"{entropy:.2f}"
            if entropy > 7.5: ent_label += " (High/Packed)"
            elif entropy < 2.0: ent_label += " (Low/Text)"
            
            info = {
                "Name": up.name,
                "Size": format_size(len(data_bytes)),
                "Entropy": ent_label,
                "MD5": hashes["MD5"],
                "SHA-1": hashes["SHA-1"],
                "SHA-256": hashes["SHA-256"],
                "Anomalies": anoms
            }
            
            st.code(info["SHA-256"], language="text")
            st.caption("SHA-256 Signature")
            
            if anoms:
                for a in anoms:
                    st.error(a)
            else:
                st.success("No Obvious Anomalies Detected")
                
            # Hex Viewer
            with st.expander("🔢 Hex Viewer"):
                st.text(get_hex_preview(data_bytes))
                
            # PDF Report
            if st.button(f"📄 Report ({key})"):
                pdf_bytes = create_pdf_report(up.name, info)
                if pdf_bytes:
                    b64_pdf = pdf_bytes # Bytes
                    st.download_button(
                        label="Download PDF",
                        data=pdf_bytes,
                        file_name=f"report_{up.name}.pdf",
                        mime="application/pdf"
                    )
            
            # OSINT Trace
            with st.expander("🌐 Internet Trace (OSINT)"):
                st.caption("Check if this file exists online.")
                vt_url = f"https://www.virustotal.com/gui/file/{hashes['SHA-256']}"
                st.link_button("VirusTotal Search (Hash)", vt_url)
                
                col_osint_1, col_osint_2 = st.columns(2)
                with col_osint_1:
                    st.link_button("Google Lens 🔍", "https://lens.google.com/")
                with col_osint_2:
                    st.link_button("TinEye 👁️", "https://tineye.com/")
                st.info("Use these external tools to reverse-search the image visual content.")

        return data_bytes, info

    with col1:
        file_a, info_a = process_file_ui("file_a", "File A (Original)")

    with col2:
        file_b, info_b = process_file_ui("file_b", "File B (Suspect)")
                
    st.markdown("---")
    
    # Comparison Table
    if file_a or file_b:
        st.subheader("📊 Comparative Analysis")
        
        comp_data = []
        fields = ["Name", "Size", "MD5", "SHA-1", "SHA-256"]
        
        for f in fields:
            val_a = info_a.get(f, "—")
            val_b = info_b.get(f, "—")
            
            status = "Waiting..."
            if file_a and file_b:
                if val_a == val_b:
                    status = "✅ MATCH"
                else:
                    status = "❌ DIFFERENT"
            
            comp_data.append({"Field": f, "File A": val_a, "File B": val_b, "Status": status})
            
        df = pd.DataFrame(comp_data)
        
        def highlight_diff(row):
            colors = ['background-color: #1e1e1e'] * 4
            if row.Status == "❌ DIFFERENT":
                colors = ['background-color: #3d0000'] * 4
            elif row.Status == "✅ MATCH":
                colors = ['background-color: #002b00'] * 4
            return colors

        st.dataframe(df.style.apply(highlight_diff, axis=1), use_container_width=True, hide_index=True)
