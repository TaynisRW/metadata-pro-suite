import streamlit as st
import pandas as pd
from metadata_utils import load_metadata, get_readable_metadata, update_metadata, get_supported_tags, get_tag_info, get_image_details, get_gps_coordinates, shift_exif_dates
import io
import base64
import zipfile
import requests
from PIL import ImageGrab

def run_metadata_editor():
    # --- CUSTOM IMAGE INFO GRID CSS ---
    st.markdown("""
    <style>
        /* --- TERMINAL INFO TABLE --- */
        .terminal-container {
            background-color: #0c0c0c;
            border: 1px solid #333;
            border-left: 3px solid #00d4ff; /* Tech Accent */
            border-radius: 2px;
            padding: 15px;
            margin-top: 15px;
            font-family: 'JetBrains Mono', 'Consolas', monospace;
            font-size: 0.85em;
            box-shadow: 0 0 15px rgba(0,0,0,0.5);
            position: relative;
        }
        /* "Terminal Header" decoration */
        .terminal-container::before {
            content: "SYSTEM_DIAGNOSTICS > IMAGE_METADATA";
            display: block;
            color: #555;
            font-size: 0.7em;
            margin-bottom: 10px;
            border-bottom: 1px dashed #333;
            padding-bottom: 5px;
            letter-spacing: 1px;
        }
        
        .term-row {
            display: grid;
            grid-template-columns: 140px 1fr; /* Fixed Key Width | Flexible Value */
            border-bottom: 1px solid #1a1a1a;
            padding: 4px 0;
            align-items: baseline;
        }
        .term-row:last-child { border-bottom: none; }
        
        .term-key {
            color: #008f11; /* Matrix Green / Dim Green */
            font-weight: bold;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            font-size: 0.8em;
            opacity: 0.9;
        }
        .term-key::after {
            content: ":";
            color: #555;
            margin-left: 2px;
        }
        
        .term-val {
            color: #e0e0e0;
            word-break: break-all;
            padding-left: 10px;
        }
        /* Highlight specific risky values if needed */
        .term-val.highlight { color: #ffaa00; }
        
        /* --- CANVAS CONTAINER --- */
        .canvas-container {
            display: flex;
            justify-content: center;
            align-items: center;
            background-color: #000000;
            background-image: 
                linear-gradient(#1a1a2e 1px, transparent 1px),
                linear-gradient(90deg, #1a1a2e 1px, transparent 1px);
            background-size: 20px 20px;
            border: 1px solid #00d4ff;
            padding: 1rem;
            height: 60vh;
            overflow: hidden;
            position: relative;
        }
        .canvas-container img {
            max-height: 100%;
            max-width: 100%;
            object-fit: contain;
            box-shadow: 0 0 30px rgba(0, 212, 255, 0.2);
            border: 1px solid #333;
        }
        .canvas-container::after {
            content: "PREVIEW MATRIX";
            position: absolute;
            top: 5px;
            right: 10px;
            color: #00d4ff;
            font-size: 0.7em;
            opacity: 0.5;
            pointer-events: none;
        }
    </style>
    """, unsafe_allow_html=True)


    # --- STATE ---
    if 'current_metadata' not in st.session_state:
        st.session_state.current_metadata = {}
    if 'original_file_bytes' not in st.session_state:
        st.session_state.original_file_bytes = None
    if 'img_preview' not in st.session_state:
        st.session_state.img_preview = None
    if 'exif_dict' not in st.session_state:
        st.session_state.exif_dict = None
    if 'show_info' not in st.session_state:
        st.session_state.show_info = True

    # --- TOP BAR ACTIONS ---
    m1, m2, m3, m4, m5, m6, spacer, m_login = st.columns([1, 1, 1, 1, 1, 1, 4, 1])

    with m1:
        with st.popover("📁 File", use_container_width=True):
            if st.button("New / Clear", use_container_width=True):
                 st.session_state.img_preview = None
                 st.session_state.current_metadata = {}
                 st.session_state.original_file_bytes = None
                 st.session_state.exif_dict = None
                 st.session_state.file_hash = None
                 st.rerun()
            if st.session_state.original_file_bytes:
                 fname = "backup_original.jpg" 
                 if 'uploaded_file' in locals() and uploaded_file:
                     fname = f"backup_{uploaded_file.name}"
                 st.download_button(
                     label="Download Backup (Original)",
                     data=st.session_state.original_file_bytes,
                     file_name=fname,
                     mime="application/octet-stream",
                     use_container_width=True
                 )
    with m2:
        with st.popover("⚙️ Edit", use_container_width=True):
            if st.button("Reload Original Data", use_container_width=True):
                if st.session_state.original_file_bytes:
                     exif_dict, _ = load_metadata(st.session_state.original_file_bytes)
                     if exif_dict:
                        st.session_state.current_metadata = get_readable_metadata(exif_dict)
                     else:
                        st.session_state.current_metadata = {}
                     st.rerun()
            if st.button("Clear All Metadata", use_container_width=True):
                st.session_state.current_metadata = {}
                st.rerun()
    with m3:
        with st.popover("👁️ View", use_container_width=True):
            if st.checkbox("Show Image Info", value=st.session_state.show_info):
                st.session_state.show_info = True
            else:
                st.session_state.show_info = False
            if 'compare_mode' not in st.session_state: st.session_state.compare_mode = False
            if st.checkbox("Compare Mode", value=st.session_state.compare_mode):
                 st.session_state.compare_mode = True
            else:
                 st.session_state.compare_mode = False
    with m4:
        with st.popover("❓ Help", use_container_width=True):
            lang_es = st.toggle("🇪🇸 Español / 🇺🇸 English", value=False)
            
            if lang_es:
                st.markdown("### 📘 Metadata Pro v2.0")
                st.markdown("""
                **La Suite Definitiva de Análisis Forense y Edición**
                
                **🚀 Funciones Principales:**
                *   **Edición en Vivo**: Haz doble clic en cualquier celda de la tabla para editar. Guardado automático.
                *   **Detección de Dispositivo**: Infiere automáticamente si la foto fue tomada por un _Smartphone_, _DSLR_ o _Webcam_.
                *   **Geolocalización**: Ve la ubicación GPS exacta y la dirección en el mapa.
                *   **Procesamiento por Lotes**: Usa el panel lateral para editar Autor/Copyright en más de 50 imágenes a la vez.
                
                **🛠️ Herramientas:**
                *   **Desplazamiento Temporal**: Corrige fechas incorrectas de la cámara sumando/restando horas o días.
                *   **Respaldo**: "Download Original" mantiene tu archivo original seguro.
                *   **Comparación**: Sube una imagen de referencia para ver diferencias en metadatos.
                
                **🛡️ Seguridad:**
                *   Cambia al modo **Inspector de Seguridad** en la barra lateral para analizar Malware, Hex dumps y Esteganografía.
                """)
            else:
                st.markdown("### 📘 Metadata Pro v2.0")
                st.markdown("""
                **The Ultimate Forensic & Editing Suite**
                
                **🚀 Core Features:**
                *   **Live Editing**: Double-click any cell in the Inspector table to edit. Auto-saves properly.
                *   **Device Detection**: Automatically infers if the photo was taken by a _Smartphone_, _DSLR_, or _Webcam_.
                *   **Geolocation**: View exact GPS location and address on the map.
                *   **Batch Processing**: Use the sidebar panel to edit Author/Copyright for 50+ images at once.
                
                **🛠️ Tools:**
                *   **Time Shifter**: Fix incorrect camera dates by shifting hours/days.
                *   **Backup**: "Download Original" keeps your raw file safe.
                *   **Comparison**: Upload a reference image to spot metadata differences.
                
                **🛡️ Security:**
                *   Switch to the **Security Inspector** sidebar mode to analyze Malware, Hex dumps, and Steganography.
                """)

    with m5:
        with st.popover("🕐 Time", use_container_width=True):
            st.markdown("### ⏰ Time Shifter")
            shift_days = st.number_input("Days", value=0, step=1, key="toolbar_days")
            shift_hours = st.number_input("Hours", value=0, step=1, key="toolbar_hours")
            if st.button("Apply Shift", use_container_width=True):
                if st.session_state.exif_dict:
                    count = shift_exif_dates(st.session_state.exif_dict, hours=shift_hours, days=shift_days)
                    if count > 0:
                        st.session_state.current_metadata = get_readable_metadata(st.session_state.exif_dict)
                        st.success(f"Shifted {count} timestamps!")
                        st.rerun()
                    else:
                        st.warning("No date tags found.")
    
    with m6:
        with st.popover("⚡ Batch", use_container_width=True):
            st.markdown("### ⚡ Batch Processing")
            st.caption("Apply changes to multiple files.")
            batch_files = st.file_uploader("Upload Batch", accept_multiple_files=True, type=["jpg", "png", "tiff"], key="toolbar_batch")
            
            b_artist = st.text_input("Set Artist", placeholder="John Doe", key="toolbar_artist")
            b_copyright = st.text_input("Set Copyright", placeholder="© 2024", key="toolbar_copyright")
            b_clear_gps = st.checkbox("Clear GPS Data", key="toolbar_gps")
            
            st.caption("Time Shift")
            b_days = st.number_input("Days", 0, step=1, key="toolbar_b_days")
            b_hours = st.number_input("Hours", 0, step=1, key="toolbar_b_hours")
            
            if st.button("Process Batch", use_container_width=True):
                if not batch_files:
                    st.warning("Upload files first.")
                else:
                    progress_bar = st.progress(0)
                    zip_buffer = io.BytesIO()
                    
                    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                        for i, f in enumerate(batch_files):
                            try:
                                f_bytes = f.read()
                                exif, _ = load_metadata(f_bytes)
                                
                                if not exif: exif = {"0th":{}, "Exif":{}, "GPS":{}}
                                
                                # Apply Changes
                                if b_artist:
                                    import piexif
                                    exif["0th"][piexif.ImageIFD.Artist] = b_artist.encode('utf-8')
                                
                                if b_copyright:
                                    import piexif
                                    exif["0th"][piexif.ImageIFD.Copyright] = b_copyright.encode('utf-8')
                                
                                if b_clear_gps:
                                    exif["GPS"] = {}
                                
                                if b_days != 0 or b_hours != 0:
                                    shift_exif_dates(exif, days=b_days, hours=b_hours)
                                    
                                # Save
                                new_bytes = update_metadata(f_bytes, get_readable_metadata(exif)) 
                                if not new_bytes: new_bytes = f_bytes
                                
                                zf.writestr(f"processed_{f.name}", new_bytes)
                                
                            except Exception as e:
                                pass 
                            
                            progress_bar.progress((i + 1) / len(batch_files))
                            
                    st.success(f"Processed {len(batch_files)} images!")
                    
                    st.download_button(
                        label="Download ZIP",
                        data=zip_buffer.getvalue(),
                        file_name="processed_images.zip",
                        mime="application/zip",
                        use_container_width=True
                    )
    
    with m_login:
        if st.button("Login"):
            st.toast("Login feature coming soon!")

    st.markdown("---")

    # --- SIDEBAR TOOLS ---
    with st.sidebar:
        st.title("🛠️ Tools")
        tab_upload, tab_url, tab_paste = st.tabs(["📂 Upload", "🌐 URL", "📋 Paste"])
        new_bytes = None
        
        with tab_upload:
            uploaded_file = st.file_uploader("Choose File", type=["jpg", "jpeg", "png", "tiff"], label_visibility="collapsed")
            if uploaded_file:
                new_bytes = uploaded_file.read()
                uploaded_file.seek(0)
        with tab_url:
            url = st.text_input("Image URL", placeholder="https://example.com/image.jpg")
            if url:
                if st.button("Load from URL"):
                    try:
                        response = requests.get(url, timeout=5)
                        response.raise_for_status()
                        if 'image' in response.headers.get('content-type', ''):
                            new_bytes = response.content
                        else:
                            st.error("URL is not an image.")
                    except Exception as e:
                        st.error(f"Error loading URL: {e}")
        with tab_paste:
            st.write("Copy an image to clipboard and click below:")
            if st.button("Paste from Clipboard", use_container_width=True):
                try:
                    img_data = ImageGrab.grabclipboard()
                    if isinstance(img_data, list):
                        st.warning("You copied a text/path. Please copy the actual image data.")
                    elif img_data:
                        buf = io.BytesIO()
                        img_data.save(buf, format="PNG")
                        new_bytes = buf.getvalue()
                    else:
                        st.info("Clipboard is empty or contains non-image data.")
                except Exception as e:
                    st.error(f"Clipboard Error: {e}")

        if new_bytes:
            current_file_hash = hash(new_bytes)
            if 'file_hash' not in st.session_state or st.session_state.file_hash != current_file_hash:
                st.session_state.file_hash = current_file_hash
                st.session_state.original_file_bytes = new_bytes
                exif_dict, img = load_metadata(st.session_state.original_file_bytes)
                st.session_state.img_preview = img
                st.session_state.exif_dict = exif_dict
                if exif_dict:
                    st.session_state.current_metadata = get_readable_metadata(exif_dict)
                else:
                    st.session_state.current_metadata = {}

        st.markdown("---")
        
        
        st.title("➕ Add Metadata")
        
        supported_tags = get_supported_tags()
        selected_tag = st.selectbox("Tag", options=[""] + supported_tags, format_func=lambda x: x.split(": ")[1] if x else "Select tag...", label_visibility="collapsed")
        if selected_tag:
            info = get_tag_info(selected_tag)
            st.caption(f"ℹ️ {info['desc']}")
            if info['example']: st.caption(f"Ex: `{info['example']}`")
        new_val = st.text_input("Value", key="new_tag_val", placeholder="Enter value...")
        if st.button("➕ Add to List", use_container_width=True):
            if selected_tag and new_val:
                st.session_state.current_metadata[selected_tag] = new_val
                st.success(f"Added {selected_tag}")
                st.rerun()


    # --- MAIN WORKSPACE ---
    if st.session_state.img_preview:
        col_canvas, col_inspector = st.columns([2, 1])
        with col_canvas:
            st.markdown("### 🖼️ Canvas")
            try:
                img_format = st.session_state.img_preview.format if st.session_state.img_preview.format else "JPEG"
                mime_type = f"image/{img_format.lower()}"
                encoded_string = base64.b64encode(st.session_state.original_file_bytes).decode()
                st.markdown(f"""
                <div class="canvas-container">
                    <img src="data:{mime_type};base64,{encoded_string}" alt="Preview">
                </div>
                """, unsafe_allow_html=True)
            except Exception as e:
                st.error(f"Display Error: {e}")
            
            with col_canvas:
                details = get_image_details(
                    st.session_state.img_preview, 
                    len(st.session_state.original_file_bytes), 
                    st.session_state.exif_dict,
                    st.session_state.original_file_bytes
                )
            
            if st.session_state.show_info:
                st.markdown(f"""
                <div class="terminal-container">
                    <div class="term-row"><div class="term-key">Format</div><div class="term-val">{details['Format']}</div></div>
                    <div class="term-row"><div class="term-key">File Size</div><div class="term-val">{details['File Size']}</div></div>
                    <div class="term-row"><div class="term-key">Resolution</div><div class="term-val">{details['Resolution']}</div></div>
                    <div class="term-row"><div class="term-key">Signature</div><div class="term-val" title="{details.get('_full_hash', '')}">{details['Signature (SHA-256)']}</div></div>
                    <div class="term-row"><div class="term-key">Device</div><div class="term-val">{details['Device Type']}</div></div>
                    <div class="term-row"><div class="term-key">Camera</div><div class="term-val">{details['Camera']}</div></div>
                    <div class="term-row"><div class="term-key">Settings</div><div class="term-val">{details['Settings']}</div></div>
                    <div class="term-row"><div class="term-key">Accessed</div><div class="term-val">{details['Last Opened']}</div></div>
                    <div class="term-row"><div class="term-key">Created</div><div class="term-val">{details['Creation Date']}</div></div>
                    <div class="term-row"><div class="term-key">Modified</div><div class="term-val">{details['Modification Date']}</div></div>
                    <div class="term-row"><div class="term-key">Location</div><div class="term-val">{details.get('Location Name', 'Unknown')}</div></div>
                </div>
                """, unsafe_allow_html=True)
                
            if st.session_state.get('compare_mode', False):
                st.markdown("---")
                st.markdown("### ⚖️ Compare Metadata")
                
                if 'compare_ref_bytes' not in st.session_state:
                    st.session_state.compare_ref_bytes = None

                def on_ref_upload():
                    if st.session_state.ref_uploader:
                        st.session_state.compare_ref_bytes = st.session_state.ref_uploader.read()
                    else:
                        st.session_state.compare_ref_bytes = None

                # Compare Tabs
                c_tab1, c_tab2, c_tab3 = st.tabs(["📂 Upload", "🌐 URL", "📋 Paste"])
                
                with c_tab1:
                    st.file_uploader("Upload Reference Image", type=["jpg", "png", "tiff"], key="ref_uploader", on_change=on_ref_upload)
                
                with c_tab2:
                    ref_url = st.text_input("Ref Image URL", placeholder="https://example.com/ref.jpg", key="ref_url_input")
                    if ref_url:
                        if st.button("Load Reference", key="ref_url_btn"):
                            try:
                                response = requests.get(ref_url, timeout=5)
                                response.raise_for_status()
                                if 'image' in response.headers.get('content-type', ''):
                                    st.session_state.compare_ref_bytes = response.content
                                else:
                                    st.error("URL is not an image.")
                            except Exception as e:
                                st.error(f"Error: {e}")

                with c_tab3:
                    if st.button("Paste Reference", use_container_width=True, key="ref_paste_btn"):
                        try:
                            img_data = ImageGrab.grabclipboard()
                            if isinstance(img_data, list):
                                st.warning("Text copied. Copy an image.")
                            elif img_data:
                                buf = io.BytesIO()
                                img_data.save(buf, format="PNG")
                                st.session_state.compare_ref_bytes = buf.getvalue()
                            else:
                                st.info("Clipboard empty/no image.")
                        except Exception as e:
                            st.error(f"Clipboard Error: {e}")

                if st.session_state.compare_ref_bytes:
                    ref_bytes = st.session_state.compare_ref_bytes
                    ref_exif, _ = load_metadata(ref_bytes)
                    ref_readable = get_readable_metadata(ref_exif) if ref_exif else {}
                    import hashlib
                    ref_hash = hashlib.sha256(ref_bytes).hexdigest()
                    curr_hash = details.get("_full_hash", "N/A")
                    hash_status = "Same" if ref_hash == curr_hash else "Different"
                    all_keys = set(st.session_state.current_metadata.keys()) | set(ref_readable.keys())
                    diff_data = []
                    diff_data.append({"Tag": "File Signature (SHA-256)", "Current": curr_hash[:12]+"...", "Reference": ref_hash[:12]+"...", "Status": hash_status})
                    for k in sorted(all_keys):
                        curr_val = st.session_state.current_metadata.get(k, "—")
                        ref_val = ref_readable.get(k, "—")
                        status = "Same"
                        if curr_val != ref_val:
                            status = "Different" if (curr_val != "—" and ref_val != "—") else "Unique"
                        diff_data.append({"Tag": k, "Current": curr_val, "Reference": ref_val, "Status": status})
                    df_diff = pd.DataFrame(diff_data)
                    def color_diff(val):
                        if val == "Different": return 'background-color: #8B0000'
                        if val == "Unique": return 'background-color: #8B8000'
                        return 'background-color: #1e1e1e'
                    st.dataframe(df_diff.style.map(color_diff, subset=['Status']), use_container_width=True, hide_index=True)
                else:
                    st.info("Upload a second image to verify metadata differences.")
                
                coords = get_gps_coordinates(st.session_state.exif_dict)
                if coords:
                    st.markdown("### 📍 Location")
                    lat, lon = coords
                    from metadata_utils import get_location_name
                    loc_name = get_location_name(lat, lon)
                    if loc_name: st.markdown(f"**{loc_name}**")
                    df_map = pd.DataFrame({'lat': [lat], 'lon': [lon]})
                    st.map(df_map, zoom=12, use_container_width=True)
                    st.caption(f"Coordinates: {lat:.5f}, {lon:.5f}")

        with col_inspector:
            st.markdown("### 📝 Inspector")
            if not st.session_state.current_metadata:
                 st.warning("No Metadata")
            data = [{"Key": k, "Value": v} for k, v in st.session_state.current_metadata.items()]
            if data:
                df = pd.DataFrame(data)
                edited_df = st.data_editor(
                    df,
                    use_container_width=True,
                    hide_index=True,
                    num_rows="dynamic",
                    column_config={
                        "Key": st.column_config.TextColumn("Tag Name", disabled=True),
                        "Value": st.column_config.TextColumn("Value")
                    },
                    key="metadata_editor"
                )
                updated_map = {row["Key"]: row["Value"] for index, row in edited_df.iterrows()}
                if updated_map != st.session_state.current_metadata:
                     st.session_state.current_metadata = updated_map
                     st.rerun()
                st.markdown("---")
                output_format = st.selectbox("Output Format", ["Original", "JPEG", "PNG", "TIFF"], index=0)
                if st.button("💾 Export Image", use_container_width=True):
                    target_fmt = st.session_state.img_preview.format if output_format == "Original" else output_format
                    st.session_state.current_metadata["output_format"] = target_fmt
                    try:
                        processed_bytes = update_metadata(st.session_state.original_file_bytes, st.session_state.current_metadata)
                        if processed_bytes:
                             fname = uploaded_file.name if uploaded_file else "image"
                             fname_root = fname.rsplit('.', 1)[0]
                             ext = target_fmt.lower()
                             if ext == "jpeg": ext = "jpg"
                             new_filename = f"{fname_root}_pro.{ext}"
                             mime_type = f"image/{target_fmt.lower()}"
                             st.download_button(
                                label="Start Download",
                                data=processed_bytes,
                                file_name=new_filename,
                                mime=mime_type,
                                type="primary",
                                use_container_width=True
                            )
                    except Exception as e:
                        st.error(f"Export Failed: {e}")
            else:
                st.info("Add metadata from the toolbar to see it here.")
    else:
        st.markdown("""
        <div style="text-align: center; padding: 5rem; color: #555;">
            <h1>Metadata Pro</h1>
            <p>Import an image from the sidebar to begin editing.</p>
            <div style="font-size: 4rem;">📸</div>
        </div>
        """, unsafe_allow_html=True)
