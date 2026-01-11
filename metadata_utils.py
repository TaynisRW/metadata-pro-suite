import piexif
from PIL import Image
import io
from datetime import datetime

def load_metadata(image_bytes):
    """
    Loads metadata from image bytes.
    Returns a dictionary of metadata and the original image object.
    """
    try:
        img = Image.open(io.BytesIO(image_bytes))
        
        # Handle cases where image might not have 'exif' info
        if 'exif' in img.info:
            exif_dict = piexif.load(img.info['exif'])
        else:
            exif_dict = {"0th":{}, "Exif":{}, "GPS":{}, "1st":{}, "thumbnail":None}
            
        return exif_dict, img
    except Exception as e:
        print(f"Error loading metadata: {e}")
        return None, None

def get_readable_metadata(exif_dict):
    """
    Converts raw piexif dict into a more readable format for the UI.
    We will focus on common fields for now.
    """
    readable = {}
    
    # helper to decode bytes to string if needed
    def decode_if_bytes(val):
        if isinstance(val, bytes):
            try:
                return val.decode('utf-8').replace('\x00', '')
            except:
                return str(val)
        return val

    # Helper to process IFD
    def process_ifd(ifd_name, ifd_data):
        if ifd_name not in piexif.TAGS:
            return
            
        for tag, value in ifd_data.items():
            try:
                # Try to get name from piexif
                tag_name = piexif.TAGS[ifd_name].get(tag, {}).get("name", f"UnknownTag_{tag}")
                readable[f"{ifd_name}: {tag_name}"] = decode_if_bytes(value)
            except Exception as e:
                # Fallback for any decoding error
                readable[f"{ifd_name}: Tag_{tag}"] = str(value)

    # 0th IFD
    if "0th" in exif_dict:
        process_ifd("Image", exif_dict["0th"]) # piexif uses 'Image' key in TAGS for 0th

    # Exif IFD
    if "Exif" in exif_dict:
        process_ifd("Exif", exif_dict["Exif"])
            
    # GPS IFD
    if "GPS" in exif_dict:
        process_ifd("GPS", exif_dict["GPS"])

    return readable

def update_metadata(original_image_bytes, new_data_dict):
    """
    Updates the metadata of the image with new values.
    new_data_dict: Dictionary where keys are "Group: TagName" and values are the new values.
    """
    img = Image.open(io.BytesIO(original_image_bytes))
    
    try:
        exif_dict = piexif.load(img.info['exif'])
    except:
        exif_dict = {"0th":{}, "Exif":{}, "GPS":{}, "1st":{}, "thumbnail":None}

    # Map readable names back to tags
    # This is a bit complex because we flipped it. 
    # For a simple robust app, we might just explicitly handle specific fields or search.
    # To be generic, we iterate through piexif.TAGS.
    
    for key, new_val in new_data_dict.items():
        if not key.strip(): continue
        
        try:
            group, tag_name = key.split(": ", 1)
            
            target_ifd = None
            tag_map = None
            
            if group == "Image":
                target_ifd = "0th"
                tag_map = piexif.TAGS["Image"]
            elif group == "Exif":
                target_ifd = "Exif"
                tag_map = piexif.TAGS["Exif"]
            elif group == "GPS":
                target_ifd = "GPS"
                tag_map = piexif.TAGS["GPS"]
            
            if target_ifd and tag_map:
                # Find tag ID by name
                found_tag_id = None
                for tag_id, info in tag_map.items():
                    if info["name"] == tag_name:
                        found_tag_id = tag_id
                        break
                
                if found_tag_id is not None:
                    # Type conversion logic could be needed here depending on the tag type.
                    # For now, we assume string for text fields.
                    # Some fields require specific types (int, rational, etc).
                    # We will try to encode strings to bytes if the original was bytes.
                    
                    # Simple heuristic: if it was bytes, encode back to bytes.
                    # If we don't know, we try to see what piexif expects? 
                    # Actually piexif is strict. We should probably only allow editing string fields for safety in this MVP,
                    # or handle types carefully.
                    
                    # For the user's specific example (Software, Artist), they are strings/bytes.
                    
                    if isinstance(new_val, str):
                         exif_dict[target_ifd][found_tag_id] = new_val.encode('utf-8')
                    else:
                         exif_dict[target_ifd][found_tag_id] = new_val

        except Exception as e:
            print(f"Skipping key {key}: {e}")

    # Sanitize Exif Data before Dump
    # piexif is extremely strict about types (Rational must be tuple, not bytes).
    # Many cameras write valid bytes that piexif can READ but crashes on DUMP if not converted.
    # We iterate and remove any tag that is strictly Rational/SRational but is currently bytes.
    for ifd in ["0th", "Exif", "GPS", "1st"]:
        if ifd in exif_dict:
            tags_to_delete = []
            for tag, value in exif_dict[ifd].items():
                try:
                    # Check what piexif thinks this tag should be
                    # tag_info is usually {"name": "...", "type": INT}
                    tag_info = piexif.TAGS[ifd].get(tag)
                    if tag_info:
                        type_id = tag_info.get("type")
                        # Types 5 (Rational) and 10 (SRational) require tuples (num, den).
                        # If we have bytes, valid or not, piexif.dump WILL crash.
                        if type_id in [5, 10]:
                            if isinstance(value, bytes):
                                # We can't easily parse untyped bytes back to rational without knowing endianness/format perfectly
                                # Safest to delete to ensure Export works.
                                tags_to_delete.append(tag)
                except:
                    pass
            
            for t in tags_to_delete:
                del exif_dict[ifd][t]
                
    try:
        exif_bytes = piexif.dump(exif_dict)
    except Exception as e:
        print(f"Dump error: {e}. Attempting aggressive cleanup.")
        # If it still fails, it might be an unknown tag issue. 
        # Last resort: Strip strictly unknown tags?
        # For now, let's hope the type fix resolves the rational issues.
        raise e
    
    output = io.BytesIO()
    
    # Handle Format Conversion
    target_format = new_data_dict.get("output_format", img.format)
    # Default to JPEG if unknown, but generally img.format is set.
    if not target_format: target_format = "JPEG"
    
    # Normalize
    target_format = target_format.upper()
    if target_format == "JPG": target_format = "JPEG"
    
    # Mode Conversions
    if target_format == "JPEG":
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")
    
    # Save with specific parameters based on format
    save_params = {"exif": exif_bytes}
    
    # PNG specific: optimizations can be added here, but standard save works.
    # Note: 'format' argument in save takes the standard string (JPEG, PNG, TIFF)
    
    try:
        img.save(output, format=target_format, **save_params)
    except Exception as e:
        # Fallback if standard save fails (some formats might reject exif arg strictly if not supported?)
        # But PNG/JPEG/TIFF/WEBP support key 'exif'.
        print(f"Save warning: {e}, trying without extra params or fallback.")
        img.save(output, format=target_format)

    return output.getvalue()

def get_supported_tags():
    """
    Returns a sorted list of all supported tags in 'Group: TagName' format.
    """
    tags = []
    for group in ["Image", "Exif", "GPS"]:
        if group in piexif.TAGS:
            for tag_id, info in piexif.TAGS[group].items():
                tags.append(f"{group}: {info['name']}")
    return sorted(tags)

def get_tag_info(tag_key):
    """
    Returns a dictionary with 'description' and 'example' for a given tag key (Group: Name).
    """
    info_map = {
        # --- Image IFD ---
        "Image: ProcessingSoftware": {"desc": "Name and version of the software used to post-process the picture.", "example": "Adobe Lightroom Classic 13.0"},
        "Image: NewSubfileType": {"desc": "A general indication of the kind of data contained in this subfile.", "example": "0 (Full-resolution image)"},
        "Image: SubfileType": {"desc": "A general indication of the kind of data contained in this subfile.", "example": "1 (Reduced-resolution image)"},
        "Image: ImageWidth": {"desc": "The number of columns of image data, equal to the number of pixels per row.", "example": "4000"},
        "Image: ImageLength": {"desc": "The number of rows of image data.", "example": "3000"},
        "Image: BitsPerSample": {"desc": "The number of bits per component.", "example": "8, 8, 8"},
        "Image: Compression": {"desc": "The compression scheme used for the image data.", "example": "6 (JPEG)"},
        "Image: PhotometricInterpretation": {"desc": "The pixel composition.", "example": "2 (RGB)"},
        "Image: Threshholding": {"desc": "For black and white photography, specifies the technique used to convert from gray to black and white.", "example": "1"},
        "Image: CellWidth": {"desc": "The width of the dithering or halftoning matrix.", "example": "4"},
        "Image: CellLength": {"desc": "The length of the dithering or halftoning matrix.", "example": "4"},
        "Image: FillOrder": {"desc": "The logical order of bits within a byte.", "example": "1"},
        "Image: DocumentName": {"desc": "The name of the document from which this image was scanned.", "example": "scanned_doc.pdf"},
        "Image: ImageDescription": {"desc": "A character string giving the title of the image.", "example": "Sunset at the beach"},
        "Image: Make": {"desc": "The manufacturer of the recording equipment.", "example": "Canon"},
        "Image: Model": {"desc": "The model name or number of the equipment.", "example": "Canon EOS 5D Mark IV"},
        "Image: StripOffsets": {"desc": "For each strip, the byte offset of that strip.", "example": "1024"},
        "Image: Orientation": {"desc": "The image orientation (1=TopLeft, 3=BottomRight, 6=RightTop, 8=LeftBottom).", "example": "1"},
        "Image: SamplesPerPixel": {"desc": "The number of components per pixel.", "example": "3"},
        "Image: RowsPerStrip": {"desc": "The number of rows per strip.", "example": "100"},
        "Image: StripByteCounts": {"desc": "For each strip, the number of bytes in the strip after compression.", "example": "50000"},
        "Image: XResolution": {"desc": "The number of pixels per ResolutionUnit in the ImageWidth direction.", "example": "300"},
        "Image: YResolution": {"desc": "The number of pixels per ResolutionUnit in the ImageLength direction.", "example": "300"},
        "Image: PlanarConfiguration": {"desc": "Indicates whether pixel components are recorded in chunky or planar format.", "example": "1 (Chunky)"},
        "Image: ResolutionUnit": {"desc": "The unit for measuring XResolution and YResolution (1=None, 2=Inch, 3=cm).", "example": "2"},
        "Image: TransferFunction": {"desc": "A transfer function for the image, described in tabular style.", "example": "[0, 1, 2...]"},
        "Image: Software": {"desc": "Name and version of the software or firmware of the camera or image input device.", "example": "Adobe Photoshop 2024"},
        "Image: DateTime": {"desc": "The date and time of image creation.", "example": "2024:01:01 12:00:00"},
        "Image: Artist": {"desc": "Person who created the image.", "example": "John Doe"},
        "Image: WhitePoint": {"desc": "The chromaticity of the white point of the image.", "example": "313/1000, 329/1000"},
        "Image: PrimaryChromaticities": {"desc": "The chromaticity of the three primary colors of the image.", "example": "640/1000, 330/1000..."},
        "Image: ColorMap": {"desc": "A color map for palette color images.", "example": "[0, 255...]"},
        "Image: TransferRange": {"desc": "Expands the range of the transfer function.", "example": "[0, 255]"},
        "Image: JPEGProc": {"desc": "JPEG processing algorithm.", "example": "1"},
        "Image: JPEGInterchangeFormat": {"desc": "The offset to the start byte of the SOI marker.", "example": "2048"},
        "Image: JPEGInterchangeFormatLength": {"desc": "The number of bytes of JPEG data.", "example": "5000"},
        "Image: YCbCrCoefficients": {"desc": "Matrix coefficients for transformation from RGB to YCbCr.", "example": "299/1000, 587/1000, 114/1000"},
        "Image: YCbCrSubSampling": {"desc": "The sampling ratio of chrominance components in relation to luminance.", "example": "2, 1"},
        "Image: YCbCrPositioning": {"desc": "The position of chrominance components in relation to the luminance component.", "example": "1 (Centered)"},
        "Image: ReferenceBlackWhite": {"desc": "The reference black point value and reference white point value.", "example": "0/1, 255/1, 0/1, 255/1, 0/1, 255/1"},
        "Image: Copyright": {"desc": "Copyright notice.", "example": "Copyright 2024 John Doe; All Rights Reserved"},

        # --- Exif IFD ---
        "Exif: ExposureTime": {"desc": "Exposure time, given in seconds.", "example": "1/125"},
        "Exif: FNumber": {"desc": "The F number.", "example": "5.6"},
        "Exif: ExposureProgram": {"desc": "The class of the program used by the camera to set exposure when the picture is taken.", "example": "2 (Normal program)"},
        "Exif: SpectralSensitivity": {"desc": "Indicates the spectral sensitivity of each channel of the camera used.", "example": "RA-100"},
        "Exif: ISOSpeedRatings": {"desc": "ISO Speed and ISO Latitude.", "example": "100"},
        "Exif: OECF": {"desc": "Indicates the Opto-Electric Conversion Function (OECF) specified in ISO 14524.", "example": "Complex binary data"},
        "Exif: ExifVersion": {"desc": "The version of the supported Exif standard.", "example": "0230"},
        "Exif: DateTimeOriginal": {"desc": "The date and time when the original image data was generated.", "example": "2024:01:01 12:00:00"},
        "Exif: DateTimeDigitized": {"desc": "The date and time when the image was stored as digital data.", "example": "2024:01:01 12:00:00"},
        "Exif: ComponentsConfiguration": {"desc": "Information specific to compressed data.", "example": "1, 2, 3, 0 (YCbCr)"},
        "Exif: CompressedBitsPerPixel": {"desc": "Specific to compressed data; states the compressed bits per pixel.", "example": "4/1"},
        "Exif: ShutterSpeedValue": {"desc": "Shutter speed.", "example": "7 (1/125s)"},
        "Exif: ApertureValue": {"desc": "The lens aperture.", "example": "5 (f/5.6)"},
        "Exif: BrightnessValue": {"desc": "The value of brightness.", "example": "8"},
        "Exif: ExposureBiasValue": {"desc": "The exposure bias.", "example": "-1/3"},
        "Exif: MaxApertureValue": {"desc": "The smallest F number of the lens.", "example": "14/10 (f/1.4)"},
        "Exif: SubjectDistance": {"desc": "The distance to the subject, given in meters.", "example": "5/1"},
        "Exif: MeteringMode": {"desc": "The metering mode (1=Average, 2=CenterWeighted, 3=Spot, 5=Pattern).", "example": "5"},
        "Exif: LightSource": {"desc": "The kind of light source.", "example": "1 (Daylight)"},
        "Exif: Flash": {"desc": "Flash status.", "example": "16 (Flash did not fire)"},
        "Exif: FocalLength": {"desc": "The actual focal length of the lens, in mm.", "example": "50"},
        "Exif: SubjectArea": {"desc": "The location and area of the main subject in the overall scene.", "example": "1000, 1000, 500, 500"},
        "Exif: MakerNote": {"desc": "A tag for manufacturers of Exif writers to record any desired information.", "example": "Binary Data"},
        "Exif: UserComment": {"desc": "A tag for Exif users to write keywords or comments.", "example": "Vacation 2024"},
        "Exif: SubSecTime": {"desc": "A tag used to record fractions of seconds for the DateTime tag.", "example": "50"},
        "Exif: SubSecTimeOriginal": {"desc": "A tag used to record fractions of seconds for the DateTimeOriginal tag.", "example": "50"},
        "Exif: SubSecTimeDigitized": {"desc": "A tag used to record fractions of seconds for the DateTimeDigitized tag.", "example": "50"},
        "Exif: FlashpixVersion": {"desc": "The Flashpix format version supported by a FPXR file.", "example": "0100"},
        "Exif: ColorSpace": {"desc": "The color space information tag.", "example": "1 (sRGB)"},
        "Exif: PixelXDimension": {"desc": "Valid width of meaningful image.", "example": "4000"},
        "Exif: PixelYDimension": {"desc": "Valid height of meaningful image.", "example": "3000"},
        "Exif: RelatedSoundFile": {"desc": "The name of an audio file related to the image data.", "example": "audio.wav"},
        "Exif: InteroperabilityOffset": {"desc": "Offset to the Interoperability IFD.", "example": "1000"},
        "Exif: FlashEnergy": {"desc": "Indicates the strobe energy at the time the image is captured, as measured in Beam Candle Power Seconds (BCPS).", "example": "500"},
        "Exif: SpatialFrequencyResponse": {"desc": "Records the camera or input device spatial frequency table.", "example": "Binary Data"},
        "Exif: FocalPlaneXResolution": {"desc": "Indicates the number of pixels in the image width (X) direction per FocalPlaneResolutionUnit on the camera focal plane.", "example": "5000"},
        "Exif: FocalPlaneYResolution": {"desc": "Indicates the number of pixels in the image height (Y) direction per FocalPlaneResolutionUnit on the camera focal plane.", "example": "5000"},
        "Exif: FocalPlaneResolutionUnit": {"desc": "Indicates the unit for measuring FocalPlaneXResolution and FocalPlaneYResolution.", "example": "2 (Inch)"},
        "Exif: SubjectLocation": {"desc": "Indicates the location of the main subject in the scene.", "example": "2000, 1500"},
        "Exif: ExposureIndex": {"desc": "Indicates the exposure index selected on the camera or input device at the time the image is captured.", "example": "100"},
        "Exif: SensingMethod": {"desc": "Indicates the image sensor type on the camera or input device.", "example": "2 (One-chip color area sensor)"},
        "Exif: FileSource": {"desc": "Indicates the image source.", "example": "3 (DSC)"},
        "Exif: SceneType": {"desc": "Indicates the type of scene.", "example": "1 (Directly photographed)"},
        "Exif: CFAPattern": {"desc": "Indicates the color filter array (CFA) geometric pattern of the image sensor.", "example": "Binary Data"},
        "Exif: CustomRendered": {"desc": "Indicates the use of special processing on image data.", "example": "0 (Normal process)"},
        "Exif: ExposureMode": {"desc": "Indicates the exposure mode selected on the camera.", "example": "0 (Auto exposure)"},
        "Exif: WhiteBalance": {"desc": "Indicates the white balance mode set by the camera.", "example": "0 (Auto white balance)"},
        "Exif: DigitalZoomRatio": {"desc": "Indicates the digital zoom ratio when the image was shot.", "example": "0/1 (No digital zoom)"},
        "Exif: FocalLengthIn35mmFilm": {"desc": "Indicates the equivalent focal length assuming a 35mm film camera, in mm.", "example": "50"},
        "Exif: SceneCaptureType": {"desc": "Indicates the type of scene that was shot.", "example": "0 (Standard)"},
        "Exif: GainControl": {"desc": "Indicates the degree of overall image gain adjustment.", "example": "0 (None)"},
        "Exif: Contrast": {"desc": "Indicates the direction of contrast processing applied by the camera.", "example": "0 (Normal)"},
        "Exif: Saturation": {"desc": "Indicates the direction of saturation processing applied by the camera.", "example": "0 (Normal)"},
        "Exif: Sharpness": {"desc": "Indicates the direction of sharpness processing applied by the camera.", "example": "0 (Normal)"},
        "Exif: DeviceSettingDescription": {"desc": "This tag indicates information on the picture-taking conditions of a particular camera model.", "example": "Binary Data"},
        "Exif: SubjectDistanceRange": {"desc": "Indicates the distance to the subject.", "example": "0 (Unknown)"},
        "Exif: ImageUniqueID": {"desc": "Indicates an identifier assigned uniquely to each image.", "example": "A1B2C3D4E5"},
        "Exif: CameraOwnerName": {"desc": "The owner of the camera.", "example": "Jane Doe"},
        "Exif: BodySerialNumber": {"desc": "The serial number of the body of the camera.", "example": "1234567890"},
        "Exif: LensSpecification": {"desc": "Note on the specification of the lens.", "example": "24, 70, 2.8, 2.8"},
        "Exif: LensMake": {"desc": "The specific manufacturer of the lens.", "example": "Canon"},
        "Exif: LensModel": {"desc": "The specific model name of the lens.", "example": "EF24-70mm f/2.8L II USM"},
        "Exif: LensSerialNumber": {"desc": "The serial number of the lens.", "example": "9876543210"},
        "Exif: Gamma": {"desc": "Indicates the value of coefficient gamma.", "example": "2.2"},

        # --- GPS IFD ---
        "GPS: GPSVersionID": {"desc": "Indicates the version of GPSInfoIFD.", "example": "2, 3, 0, 0"},
        "GPS: GPSLatitudeRef": {"desc": "Indicates whether the latitude is north or south latitude (N/S).", "example": "N"},
        "GPS: GPSLatitude": {"desc": "Indicates the latitude.", "example": "((41, 1), (53, 1), (23123, 1000))"},
        "GPS: GPSLongitudeRef": {"desc": "Indicates whether the longitude is east or west longitude (E/W).", "example": "E"},
        "GPS: GPSLongitude": {"desc": "Indicates the longitude.", "example": "((12, 1), (50, 1), (30000, 1000))"},
        "GPS: GPSAltitudeRef": {"desc": "Indicates the altitude used as the reference altitude.", "example": "0 (Sea level)"},
        "GPS: GPSAltitude": {"desc": "Indicates the altitude based on the reference in GPSAltitudeRef.", "example": "500/1 (500m)"},
        "GPS: GPSTimeStamp": {"desc": "Indicates the time as UTC (Coordinated Universal Time).", "example": "12, 0, 0"},
        "GPS: GPSSatellites": {"desc": "Indicates the GPS satellites used for measurements.", "example": "07"},
        "GPS: GPSStatus": {"desc": "Indicates the status of the GPS receiver when the image is recorded.", "example": "A (Measurement in progress)"},
        "GPS: GPSMeasureMode": {"desc": "Indicates the GPS measurement mode.", "example": "3 (3-dimensional)"},
        "GPS: GPSDOP": {"desc": "Indicates the GPS DOP (data degree of precision).", "example": "1.5"},
        "GPS: GPSSpeedRef": {"desc": "Indicates the unit used to express the GPS receiver speed of movement (K, M, N).", "example": "K (km/h)"},
        "GPS: GPSSpeed": {"desc": "Indicates the speed of GPS receiver movement.", "example": "60/1"},
        "GPS: GPSTrackRef": {"desc": "Indicates the reference for giving the direction of GPS receiver movement (T, M).", "example": "T (True direction)"},
        "GPS: GPSTrack": {"desc": "Indicates the direction of GPS receiver movement.", "example": "180/1"},
        "GPS: GPSImgDirectionRef": {"desc": "Indicates the reference for giving the direction of the image when it is captured (T, M).", "example": "M (Magnetic direction)"},
        "GPS: GPSImgDirection": {"desc": "Indicates the direction of the image when it was captured.", "example": "240/1"},
        "GPS: GPSMapDatum": {"desc": "Indicates the geodetic survey data used by the GPS receiver.", "example": "WGS-84"},
        "GPS: GPSDestLatitudeRef": {"desc": "Indicates whether the latitude of the destination point is north or south latitude.", "example": "N"},
        "GPS: GPSDestLatitude": {"desc": "Indicates the latitude of the destination point.", "example": "((41, 1), (53, 1), (23123, 1000))"},
        "GPS: GPSDestLongitudeRef": {"desc": "Indicates whether the longitude of the destination point is east or west longitude.", "example": "E"},
        "GPS: GPSDestLongitude": {"desc": "Indicates the longitude of the destination point.", "example": "((12, 1), (50, 1), (30000, 1000))"},
        "GPS: GPSDestBearingRef": {"desc": "Indicates the reference used for giving the bearing to the destination point.", "example": "T"},
        "GPS: GPSDestBearing": {"desc": "Indicates the bearing to the destination point.", "example": "90/1"},
        "GPS: GPSDestDistanceRef": {"desc": "Indicates the unit used to express the distance to the destination point.", "example": "K"},
        "GPS: GPSDestDistance": {"desc": "Indicates the distance to the destination point.", "example": "100/1"},
        "GPS: GPSProcessingMethod": {"desc": "A character string recording the name of the method used for location finding.", "example": "CELLID"},
        "GPS: GPSAreaInformation": {"desc": "A character string recording the name of the GPS area.", "example": "Central Park"},
        "GPS: GPSDateStamp": {"desc": "A character string recording date and time information relative to UTC.", "example": "2024:01:01"},
        "GPS: GPSDifferential": {"desc": "Indicates whether differential correction is applied to the GPS receiver.", "example": "0 (No correction)"},
    }
    
    return info_map.get(tag_key, {"desc": "Standard Metadata Field", "example": ""})

def format_bytes(size):
    # 2**10 = 1024
    power = 2**10
    n = 0
    power_labels = {0 : '', 1: 'KB', 2: 'MB', 3: 'GB', 4: 'TB'}
    while size > power:
        size /= power
        n += 1
    return f"{size:.2f} {power_labels[n]}"

from datetime import datetime

def format_exif_date(date_str):
    """
    Parses Exif date string 'YYYY:MM:DD HH:MM:SS' and returns 'DayofWeek, DD Month YYYY HH:MM AM/PM'.
    Returns Original string if parsing fails.
    """
    if not isinstance(date_str, str):
        return "N/A"
    try:
        # Exif standard format
        dt = datetime.strptime(date_str, '%Y:%m:%d %H:%M:%S')
        # Format: "Monday, 01 January 2024 - 02:30 PM"
        return dt.strftime('%A, %d %B %Y - %I:%M %p')
    except:
        return date_str

def get_decimal_from_rational(rational_tuple):
    if isinstance(rational_tuple, tuple) and len(rational_tuple) == 2:
        if rational_tuple[1] != 0:
            return rational_tuple[0] / rational_tuple[1]
    return 0

def convert_to_degrees(value):
    """
    Helper to convert GPS rational tuples (Deg, Min, Sec) to decimal degrees.
    """
    d = get_decimal_from_rational(value[0])
    m = get_decimal_from_rational(value[1])
    s = get_decimal_from_rational(value[2])
    return d + (m / 60.0) + (s / 3600.0)

def get_gps_coordinates(exif_dict):
    """
    Extracts latitude and longitude as decimal degrees from Exif data.
    Returns (lat, lon) or None if not found.
    """
    if not exif_dict or "GPS" not in exif_dict:
        return None

    gps_data = exif_dict["GPS"]
    
    # Check if necessary tags exist
    # 1: GPSLatitudeRef, 2: GPSLatitude, 3: GPSLongitudeRef, 4: GPSLongitude
    if piexif.GPSIFD.GPSLatitude in gps_data and piexif.GPSIFD.GPSLongitude in gps_data:
        try:
            lat_raw = gps_data[piexif.GPSIFD.GPSLatitude]
            lon_raw = gps_data[piexif.GPSIFD.GPSLongitude]
            
            lat = convert_to_degrees(lat_raw)
            lon = convert_to_degrees(lon_raw)
            
            # Apply References (N/S/E/W)
            if piexif.GPSIFD.GPSLatitudeRef in gps_data:
                ref = gps_data[piexif.GPSIFD.GPSLatitudeRef]
                if isinstance(ref, bytes): ref = ref.decode('utf-8')
                if ref.upper() == 'S': lat = -lat
                
            if piexif.GPSIFD.GPSLongitudeRef in gps_data:
                ref = gps_data[piexif.GPSIFD.GPSLongitudeRef]
                if isinstance(ref, bytes): ref = ref.decode('utf-8')
                if ref.upper() == 'W': lon = -lon
                
            return lat, lon
        except Exception as e:
            print(f"GPS Parse Error: {e}")
            return None
            
    return None

import hashlib

def get_image_details(img, file_size, exif_dict, file_bytes=None):
    """
    Returns a dictionary of formatted image details.
    """
    details = {}
    
    # 0. Hash (SHA-256)
    hash_sig = "N/A"
    if file_bytes:
        sha256 = hashlib.sha256()
        sha256.update(file_bytes)
        full_hash = sha256.hexdigest()
        link_hash = full_hash[:8] + "..." + full_hash[-8:] # Shorten for display
        hash_sig = link_hash
        details["_full_hash"] = full_hash # Hidden for comparison usage if needed
        
    details["Signature (SHA-256)"] = hash_sig
    
    # 1. Size & MP
    details["File Size"] = format_bytes(file_size)
    mp = (img.width * img.height) / 1000000
    details["Resolution"] = f"{img.width} x {img.height} ({mp:.1f} MP)"
    details["Format"] = img.format if img.format else "Unknown"
    
    # 3. Dates & Camera
    # Try to find standard dates
    created = "N/A"
    modified = "N/A"
    camera = "Unknown Camera"
    settings = "N/A"
    
    if exif_dict:
        # Helper to safely extract string
        def get_str(ifd, tag):
            if ifd in exif_dict and tag in exif_dict[ifd]:
                val = exif_dict[ifd][tag]
                if isinstance(val, bytes):
                    try: return val.decode('utf-8').strip('\x00')
                    except: return str(val)
                return str(val)
            return None

        # Creation Date (Priority: Original > Digitized > Image.DateTime)
        raw_created = get_str("Exif", piexif.ExifIFD.DateTimeOriginal)
        if not raw_created:
            raw_created = get_str("Exif", piexif.ExifIFD.DateTimeDigitized)
        if not raw_created:
            # Fallback to 0th DateTime if completely missing
             raw_created = get_str("0th", piexif.ImageIFD.DateTime)
             
        if raw_created:
            created = format_exif_date(raw_created)
        
        # Modification Date (Usually 0th DateTime)
        raw_mod = get_str("0th", piexif.ImageIFD.DateTime)
        if raw_mod:
             modified = format_exif_date(raw_mod)

        # Camera Info (Check 0th then Exif)
        make = get_str("0th", piexif.ImageIFD.Make)
        if not make: make = get_str("Exif", piexif.ImageIFD.Make) # Sometimes here
        
        model = get_str("0th", piexif.ImageIFD.Model)
        if not model: model = get_str("Exif", piexif.ImageIFD.Model)
        
        # Clean strings
        if make: make = make.strip()
        if model: model = model.strip()
        
        if make and model:
            # Dedup: If Model starts with Make (e.g. Make="Canon", Model="Canon EOS..."), just show Model
            if model.lower().startswith(make.lower()):
                camera = model
            else:
                camera = f"{make} {model}"
        elif model:
            camera = model
        elif make:
            camera = make
            
        # Settings (ISO, Aperture, Shutter)
        iso = ""
        aperture = ""
        shutter = ""
        
        if "Exif" in exif_dict:
            # ISO
            if piexif.ExifIFD.ISOSpeedRatings in exif_dict["Exif"]:
                # ISO often can be int or tuple
                val = exif_dict["Exif"][piexif.ExifIFD.ISOSpeedRatings]
                if isinstance(val, tuple): val = val[0]
                iso = f"ISO {val}"
            elif 34855 in exif_dict["Exif"]: # Fallback for newer cameras (ISOSpeed)
                val = exif_dict["Exif"][34855]
                if isinstance(val, tuple): val = val[0]
                iso = f"ISO {val}"
            
            # Aperture (FNumber)
            if piexif.ExifIFD.FNumber in exif_dict["Exif"]:
                val_rat = exif_dict["Exif"][piexif.ExifIFD.FNumber]
                val = get_decimal_from_rational(val_rat)
                # If 0, try ApertureValue tag (Tag 37378)
                if not val and piexif.ExifIFD.ApertureValue in exif_dict["Exif"]:
                     val = get_decimal_from_rational(exif_dict["Exif"][piexif.ExifIFD.ApertureValue])
                if val: aperture = f"f/{val:.1f}"
                
            # Shutter (ExposureTime)
            if piexif.ExifIFD.ExposureTime in exif_dict["Exif"]:
                val = exif_dict["Exif"][piexif.ExifIFD.ExposureTime]
                if isinstance(val, tuple):
                    shutter = f"{val[0]}/{val[1]}s"
        
        parts = [p for p in [aperture, shutter, iso] if p]
        if parts:
            settings = " ".join(parts)
            
        # Geolocation hook (if Lat/Lon exists)
        # We can add city here if we want it in the grid, but app.py handles it separately in map section.
        # But user asked for info in "Image Info". Let's stick to simple grid there.

             
    details["Creation Date"] = created
    details["Modification Date"] = modified
    details["Last Opened"] = datetime.now().strftime('%A, %d %B %Y - %I:%M %p') # Session time
    details["Camera"] = camera
    details["Device Type"] = infer_device_type(make, model)
    details["Settings"] = settings
    
    return details

def get_location_name(lat, lon):
    """
    Performs reverse geocoding using OpenStreetMap (Nominatim).
    Returns "City, Country" or "Address" string.
    """
    try:
        # Nominatim requires a user agent
        headers = {'User-Agent': 'MetadataChangerApp/1.0'}
        url = f"https://nominatim.openstreetmap.org/reverse?format=json&lat={lat}&lon={lon}&zoom=10"
        
        # Add timeout to prevent hang
        response = requests.get(url, headers=headers, timeout=3)
        if response.status_code == 200:
            data = response.json()
            address = data.get('address', {})
            
            # Construct readable location
            parts = []
            if 'city' in address: parts.append(address['city'])
            elif 'town' in address: parts.append(address['town'])
            elif 'village' in address: parts.append(address['village'])
            
            if 'state' in address: parts.append(address['state'])
            if 'country' in address: parts.append(address['country'])
            
            if parts:
                return ", ".join(parts)
            return "Unknown Location"
    except:
        return None

def infer_device_type(make, model):
    """
    Infers the type of device based on Make and Model strings.
    Returns: 'Smartphone', 'Professional Camera', 'Webcam/Tablet', or 'Unknown Device'.
    """
    if not make and not model:
        return "Unknown Device"
        
    full_str = f"{make} {model}".lower()
    
    # Smartphones
    phones = ["apple", "iphone", "samsung", "galaxy", "pixel", "huawei", "xiaomi", "redmi", "motorola", "lg", "oneplus", "oppo", "vivo", "android"]
    if any(p in full_str for p in phones):
        return "Smartphone 📱"
        
    # Professional-ish Cameras
    cameras = ["canon", "nikon", "sony", "fujifilm", "leica", "panasonic", "olympus", "hasselblad", "pentax", "lumix", "ilce", "dslr", "eos"]
    if any(c in full_str for c in cameras):
        return "Camera (DSLR/Mirrorless) 📷"
        
    # Webcams / Integrated
    webcams = ["webcam", "facetime", "logitech", "hp", "dell", "lenovo", "microsoft", "integrated camera"]
    if any(w in full_str for w in webcams):
        return "Webcam/Laptop 💻"
        
    return "Unknown Device ❓"



from datetime import timedelta

def shift_exif_dates(exif_dict, hours=0, minutes=0, days=0):
    """
    Shifts all standard Exif dates by the given delta.
    """
    delta = timedelta(days=days, hours=hours, minutes=minutes)
    
    # helper
    def adjust_tag(ifd, tag):
        if ifd in exif_dict and tag in exif_dict[ifd]:
            try:
                raw = exif_dict[ifd][tag]
                if isinstance(raw, bytes): raw = raw.decode('utf-8').strip('\x00')
                
                # Exif format: YYYY:MM:DD HH:MM:SS
                dt = datetime.strptime(str(raw), '%Y:%m:%d %H:%M:%S')
                new_dt = dt + delta
                new_str = new_dt.strftime('%Y:%m:%d %H:%M:%S')
                exif_dict[ifd][tag] = new_str.encode('utf-8')
                return True
            except:
                pass
        return False
        
    count = 0
    # Process Creation Date
    if adjust_tag("Exif", piexif.ExifIFD.DateTimeOriginal): count += 1
    # Process Digitized Date
    if adjust_tag("Exif", piexif.ExifIFD.DateTimeDigitized): count += 1
    # Process Modification Date
    if adjust_tag("0th", piexif.ImageIFD.DateTime): count += 1
    
    return count
