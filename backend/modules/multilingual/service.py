"""Module 5: Multilingual AI — Language Detection, Evaluation Metadata, and 6-Language Localization."""

from typing import Any, Dict, List, Optional, Tuple

from langdetect import DetectorFactory, LangDetectException, detect_langs

DetectorFactory.seed = 42

SUPPORTED_LANGUAGES: Dict[str, Dict[str, str]] = {
    "en": {"code": "en", "name": "English", "native_name": "English", "speech_locale": "en-IN", "font": "Inter"},
    "te": {"code": "te", "name": "Telugu", "native_name": "తెలుగు", "speech_locale": "te-IN", "font": "Noto Sans Telugu"},
    "hi": {"code": "hi", "name": "Hindi", "native_name": "हिन्दी", "speech_locale": "hi-IN", "font": "Noto Sans Devanagari"},
    "ta": {"code": "ta", "name": "Tamil", "native_name": "தமிழ்", "speech_locale": "ta-IN", "font": "Noto Sans Tamil"},
    "kn": {"code": "kn", "name": "Kannada", "native_name": "ಕನ್ನಡ", "speech_locale": "kn-IN", "font": "Noto Sans Kannada"},
    "ml": {"code": "ml", "name": "Malayalam", "native_name": "മലയാളം", "speech_locale": "ml-IN", "font": "Noto Sans Malayalam"},
}

# Unicode block ranges for deterministic script detection across Indian languages
UNICODE_SCRIPT_RANGES: Dict[str, Tuple[int, int]] = {
    "hi": (0x0900, 0x097F),  # Devanagari
    "ta": (0x0B80, 0x0BFF),  # Tamil
    "te": (0x0C00, 0x0C7F),  # Telugu
    "kn": (0x0C80, 0x0CFF),  # Kannada
    "ml": (0x0D00, 0x0D7F),  # Malayalam
}

# Localized risk levels, predictions, recommendations, and standard explanations in all 6 languages
TRANSLATIONS: Dict[str, Dict[str, str]] = {
    "en": {
        "Low Risk": "Low Risk",
        "Medium Risk": "Medium Risk",
        "High Risk": "High Risk",
        "Critical Risk": "Critical Risk",
        "Inconclusive": "Inconclusive",
        "Likely reliable": "Likely reliable",
        "Potentially misleading": "Potentially misleading",
        "Contradicted by available evidence": "Contradicted by available evidence",
        "Insufficient evidence": "Insufficient evidence",
        "Likely bona fide": "Likely bona fide",
        "Potentially synthetic or manipulated": "Potentially synthetic or manipulated",
        "Potentially manipulated": "Potentially manipulated",
        "No manipulation detected by this model": "No manipulation detected by this model",
        "Supported": "Supported",
        "Contradicted": "Contradicted",
        "Partially supported": "Partially supported",
        "unsupported_lang_notice": "Detected content appears to be in an unsupported language ({lang}). Accuracy may be reduced; please review manually or submit content in English, Telugu, Hindi, Tamil, Kannada, or Malayalam.",
        "rec_verify_official": "Verify the claim or offer directly on the official organization or government website.",
        "rec_never_pay": "Never pay registration, processing, or seat confirmation fees to unverified UPI IDs or personal bank accounts.",
        "rec_no_otp": "Never share OTPs, banking PINs, passwords, or Aadhaar/PAN details via unverified links or phone calls.",
        "rec_no_open_link": "Do not open or enter credentials on suspicious URLs; inspect the exact domain spelling carefully.",
        "rec_report_cyber": "If you encounter financial fraud or impersonation, report immediately at cybercrime.gov.in or call 1930.",
        "rec_qr_upi": "Verify the payee name and UPI VPA carefully before approving any payment from a QR code.",
        "rec_media_caution": "Treat automated media forensics as supporting signals rather than definitive proof; check original context and source metadata.",
        "rec_audio_caution": "If a voice call urges urgent money transfer or OTP sharing, hang up and call back on a known official number.",
    },
    "te": {
        "Low Risk": "తక్కువ ప్రమాదం",
        "Medium Risk": "మధ్యస్థ ప్రమాదం",
        "High Risk": "అధిక ప్రమాదం",
        "Critical Risk": "తీవ్రమైన ప్రమాదం",
        "Inconclusive": "నిర్ధారించలేము",
        "Likely reliable": "నమ్మదగినదిగా ఉంది",
        "Potentially misleading": "తప్పుదారి పట్టించే అవకాశం ఉంది",
        "Contradicted by available evidence": "అందుబాటులో ఉన్న ఆధారాలకు విరుద్ధంగా ఉంది",
        "Insufficient evidence": "తగినంత ఆధారాలు లేవు",
        "Likely bona fide": "అసలైన స్వరంగా ఉంది",
        "Potentially synthetic or manipulated": "కృత్రిమ లేదా మార్పు చేసిన స్వరంగా ఉండే అవకాశం ఉంది",
        "Potentially manipulated": "మార్పు చేసిన మీడియాగా ఉండే అవకాశం ఉంది",
        "No manipulation detected by this model": "ఈ మోడల్ ద్వారా మార్పులు గుర్తించబడలేదు",
        "Supported": "ఆధారాలతో సమర్థించబడింది",
        "Contradicted": "ఆధారాలకు విరుద్ధం",
        "Partially supported": "పాక్షికంగా సమర్థించబడింది",
        "unsupported_lang_notice": "ఈ కంటెంట్ మద్దతు లేని భాషలో ({lang}) ఉంది. ఖచ్చితత్వం తగ్గవచ్చు; దయచేసి ఇంగ్లీష్, తెలుగు, హిందీ, తమిళం, కన్నడ లేదా మలయాళంలో సమర్పించండి.",
        "rec_verify_official": "సమాచారం లేదా ఆఫర్‌ను అధికారిక సంస్థ లేదా ప్రభుత్వ వెబ్‌సైట్‌లో నేరుగా ధృవీకరించండి.",
        "rec_never_pay": "ధృవీకరించని UPI ఐడీలు లేదా వ్యక్తిగత ఖాతాలకు రిజిస్ట్రేషన్ లేదా ప్రాసెసింగ్ ఫీజులు ఎప్పుడూ చెల్లించవద్దు.",
        "rec_no_otp": "అనుమానాస్పద లింక్‌లు లేదా కాల్స్‌లో OTPలు, బ్యాంక్ PINలు, పాస్‌వర్డ్‌లు లేదా ఆధార్ వివరాలు పంచుకోవద్దు.",
        "rec_no_open_link": "అనుమానాస్పద URLలను తెరవవద్దు; డొమైన్ స్పెల్లింగ్‌ను జాగ్రత్తగా పరిశీలించండి.",
        "rec_report_cyber": "ఆర్థిక మోసం జరిగితే వెంటనే cybercrime.gov.in లో లేదా 1930 కు కాల్ చేసి ఫిర్యాదు చేయండి.",
        "rec_qr_upi": "QR కోడ్ ద్వారా చెల్లించే ముందు గ్రహీత పేరు మరియు UPI ఐడీని జాగ్రత్తగా సరిచూసుకోండి.",
        "rec_media_caution": "మీడియా విశ్లేషణ ఫలితాలను సహాయక సూచనగా మాత్రమే తీసుకోండి; అసలు మూలాన్ని కూడా తనిఖీ చేయండి.",
        "rec_audio_caution": "అత్యవసరంగా డబ్బు లేదా OTP అడిగే కాల్స్ వస్తే, కాల్ కట్ చేసి అధికారిక నంబర్‌కు తిరిగి కాల్ చేయండి.",
    },
    "hi": {
        "Low Risk": "कम जोखिम",
        "Medium Risk": "मध्यम जोखिम",
        "High Risk": "उच्च जोखिम",
        "Critical Risk": "अत्यधिक गंभीर जोखिम",
        "Inconclusive": "अनिर्णायक",
        "Likely reliable": "संभवतः विश्वसनीय",
        "Potentially misleading": "संभावित रूप से भ्रामक",
        "Contradicted by available evidence": "उपलब्ध साक्ष्यों के विपरीत",
        "Insufficient evidence": "पर्याप्त साक्ष्य नहीं",
        "Likely bona fide": "संभवतः वास्तविक आवाज़",
        "Potentially synthetic or manipulated": "संभावित रूप से सिंथेटिक या हेरफेर की गई आवाज़",
        "Potentially manipulated": "संभावित रूप से हेरफेर किया गया मीडिया",
        "No manipulation detected by this model": "इस मॉडल द्वारा कोई हेरफेर नहीं मिला",
        "Supported": "समर्थित",
        "Contradicted": "खंडित",
        "Partially supported": "आंशिक रूप से समर्थित",
        "unsupported_lang_notice": "यह सामग्री असमर्थित भाषा ({lang}) में प्रतीत होती है। सटीकता कम हो सकती है; कृपया अंग्रेज़ी, तेलुगु, हिंदी, तमिल, कन्नड़ या मलयालम में दर्ज करें।",
        "rec_verify_official": "दावे या प्रस्ताव की पुष्टि सीधे आधिकारिक संगठन या सरकारी वेबसाइट पर करें।",
        "rec_never_pay": "असत्यापित UPI आईडी या व्यक्तिगत बैंक खातों में पंजीकरण या प्रोसेसिंग शुल्क कभी न भेजें।",
        "rec_no_otp": "असत्यापित लिंक या कॉल पर OTP, बैंक पिन, पासवर्ड या आधार विवरण कभी साझा न करें।",
        "rec_no_open_link": "संदिग्ध URL न खोलें और न ही लॉगिन जानकारी दर्ज करें; डोमेन की स्पेलिंग ध्यान से जांचें।",
        "rec_report_cyber": "साइबर धोखाधड़ी की स्थिति में तुरंत cybercrime.gov.in पर रिपोर्ट करें या 1930 पर कॉल करें।",
        "rec_qr_upi": "किसी भी QR कोड से भुगतान स्वीकृत करने से पहले प्राप्तकर्ता का नाम और UPI VPA अवश्य जांचें।",
        "rec_media_caution": "स्वचालित मीडिया फोरेंसिक को अंतिम प्रमाण के बजाय सहायक संकेत के रूप में देखें; मूल स्रोत की पुष्टि करें।",
        "rec_audio_caution": "यदि कोई वॉइस कॉल तुरंत पैसे ट्रांसफर या OTP मांगती है, तो कॉल काटकर ज्ञात आधिकारिक नंबर पर वापस कॉल करें।",
    },
    "ta": {
        "Low Risk": "குறைந்த ஆபத்து",
        "Medium Risk": "நடுத்தர ஆபத்து",
        "High Risk": "அதிக ஆபத்து",
        "Critical Risk": "மிகத் தீவிர ஆபத்து",
        "Inconclusive": "முடிவு செய்ய இயலவில்லை",
        "Likely reliable": "நம்பகமானதாக இருக்கலாம்",
        "Potentially misleading": "தவறாக வழிநடத்தும் வாய்ப்புள்ளது",
        "Contradicted by available evidence": "கிடைத்த ஆதாரங்களுக்கு முரணானது",
        "Insufficient evidence": "போதுமான ஆதாரங்கள் இல்லை",
        "Likely bona fide": "உண்மையான குரலாக இருக்கலாம்",
        "Potentially synthetic or manipulated": "செயற்கை அல்லது மாற்றப்பட்ட குரலாக இருக்கலாம்",
        "Potentially manipulated": "மாற்றப்பட்ட ஊடகமாக இருக்கலாம்",
        "No manipulation detected by this model": "இந்த மாதிரியில் மாற்றம் எதுவும் கண்டறியப்படவில்லை",
        "Supported": "ஆதரிக்கப்பட்டது",
        "Contradicted": "மறுக்கப்பட்டது",
        "Partially supported": "பகுதியளவு ஆதரிக்கப்பட்டது",
        "unsupported_lang_notice": "இந்த உள்ளடக்கம் ஆதரிக்கப்படாத மொழியில் ({lang}) உள்ளது. துல்லியம் குறையலாம்; ஆங்கிலம், தெலுங்கு, இந்தி, தமிழ், கன்னடம் அல்லது மலையாளத்தில் சமர்ப்பிக்கவும்.",
        "rec_verify_official": "தகவல் அல்லது வாய்ப்பை அதிகாரப்பூர்வ நிறுவனம் அல்லது அரசு இணையதளத்தில் நேரடியாக சரிபார்க்கவும்.",
        "rec_never_pay": "சரிபார்க்கப்படாத UPI ஐடிகள் அல்லது தனிப்பட்ட வங்கி கணக்குகளுக்கு பதிவு கட்டணம் செலுத்த வேண்டாம்.",
        "rec_no_otp": "சந்தேகத்திற்குரிய இணைப்புகள் அல்லது அழைப்புகளில் OTP, வங்கி PIN, கடவுச்சொல் பகிர வேண்டாம்.",
        "rec_no_open_link": "சந்தேகத்திற்கரிய URLகளைத் திறக்காதீர்கள்; டொமைன் எழுத்துப்பிழைகளை கவனமாகப் பாருங்கள்.",
        "rec_report_cyber": "இணைய மோசடி நடந்தால் உடனடியாக cybercrime.gov.in அல்லது 1930 என்ற எண்ணில் புகார் அளிக்கவும்.",
        "rec_qr_upi": "QR குறியீடு மூலம் பணம் செலுத்தும் முன் பெறுநரின் பெயர் மற்றும் UPI ஐடியை உறுதிப்படுத்தவும்.",
        "rec_media_caution": "தானியங்கி ஊடக பகுப்பாய்வை துணை சான்றாக மட்டுமே கருதுங்கள்; அசல் மூலத்தை சரிபார்க்கவும்.",
        "rec_audio_caution": "அவசரமாக பணம் அல்லது OTP கேட்கும் அழைப்பு வந்தால், அழைப்பைத் துண்டித்து அதிகாரப்பூர்வ எண்ணில் தொடர்பு கொள்ளவும்.",
    },
    "kn": {
        "Low Risk": "ಕಡಿಮೆ ಅಪಾಯ",
        "Medium Risk": "ಮಧ್ಯಮ ಅಪಾಯ",
        "High Risk": "ಹೆಚ್ಚಿನ ಅಪಾಯ",
        "Critical Risk": "ತೀವ್ರ ಅಪಾಯ",
        "Inconclusive": "ನಿರ್ಣಯಿಸಲಾಗಲಿಲ್ಲ",
        "Likely reliable": "ವಿಶ್ವಾಸಾರ್ಹವಾಗಿರಬಹುದು",
        "Potentially misleading": "ತಪ್ಪುದಾರಿಗೆಳೆಯುವ ಸಾಧ್ಯತೆಯಿದೆ",
        "Contradicted by available evidence": "ಲಭ್ಯವಿರುವ ಸಾಕ್ಷ್ಯಗಳಿಗೆ ವಿರುದ್ಧವಾಗಿದೆ",
        "Insufficient evidence": "ಸಾಕಷ್ಟು ಸಾಕ್ಷ್ಯಗಳಿಲ್ಲ",
        "Likely bona fide": "ನೈಜ ಧ್ವನಿಯಾಗಿರಬಹುದು",
        "Potentially synthetic or manipulated": "ಕೃತಕ ಅಥವಾ ಮಾರ್ಪಡಿಸಿದ ಧ್ವನಿಯಾಗಿರಬಹುದು",
        "Potentially manipulated": "ಮಾರ್ಪಡಿಸಿದ ಮಾಧ್ಯಮವಾಗಿರಬಹುದು",
        "No manipulation detected by this model": "ಈ ಮಾದರಿಯಿಂದ ಯಾವುದೇ ಮಾರ್ಪಾಡು ಕಂಡುಬಂದಿಲ್ಲ",
        "Supported": "ಬೆಂಬಲಿತವಾಗಿದೆ",
        "Contradicted": "ವಿರುದ್ಧವಾಗಿದೆ",
        "Partially supported": "ಭಾಗಶಃ ಬೆಂಬಲಿತವಾಗಿದೆ",
        "unsupported_lang_notice": "ಈ ವಿಷಯವು ಬೆಂಬಲವಿಲ್ಲದ ಭಾಷೆಯಲ್ಲಿ ({lang}) ಇದೆ. ನಿಖರತೆ ಕಡಿಮೆಯಾಗಬಹುದು; ದಯವಿಟ್ಟು ಇಂಗ್ಲಿಷ್, ತೆಲುಗು, ಹಿಂದಿ, ತಮಿಳು, ಕನ್ನಡ ಅಥವಾ ಮಲಯಾಳಂನಲ್ಲಿ ಸಲ್ಲಿಸಿ.",
        "rec_verify_official": "ಮಾಹಿತಿ ಅಥವಾ ಉದ್ಯೋಗಾವಕಾಶವನ್ನು ಅಧಿಕೃತ ಸಂಸ್ಥೆ ಅಥವಾ ಸರ್ಕಾರಿ ವೆಬ್‌ಸೈಟ್‌ನಲ್ಲಿ ನೇರವಾಗಿ ಪರಿಶೀಲಿಸಿ.",
        "rec_never_pay": "ಪರಿಶೀಲಿಸದ UPI ಐಡಿಗಳು ಅಥವಾ ವೈಯಕ್ತಿಕ ಖಾತೆಗಳಿಗೆ ನೋಂದಣಿ ಶುಲ್ಕವನ್ನು ಎಂದಿಗೂ ಪಾವತಿಸಬೇಡಿ.",
        "rec_no_otp": "ಸಂಶಯಾಸ್ಪದ ಲಿಂಕ್‌ಗಳು ಅಥವಾ ಕರೆಗಳಲ್ಲಿ OTP, ಬ್ಯಾಂಕ್ PIN ಅಥವಾ ಪಾಸ್‌ವರ್ಡ್‌ಗಳನ್ನು ಹಂಚಿಕೊಳ್ಳಬೇಡಿ.",
        "rec_no_open_link": "ಸಂಶಯಾಸ್ಪದ URL ಗಳನ್ನು ತೆರೆಯಬೇಡಿ; ಡೊಮೇನ್ ಹೆಸರನ್ನು ಎಚ್ಚರಿಕೆಯಿಂದ ಪರಿಶೀಲಿಸಿ.",
        "rec_report_cyber": "ಸೈಬರ್ ವಂಚನೆ ನಡೆದರೆ ತಕ್ಷಣ cybercrime.gov.in ನಲ್ಲಿ ಅಥವಾ 1930 ಗೆ ಕರೆ ಮಾಡಿ ದೂರು ನೀಡಿ.",
        "rec_qr_upi": "QR ಕೋಡ್ ಮೂಲಕ ಪಾವತಿಸುವ ಮೊದಲು ಸ್ವೀಕರಿಸುವವರ ಹೆಸರು ಮತ್ತು UPI VPA ಅನ್ನು ಪರಿಶೀಲಿಸಿ.",
        "rec_media_caution": "ಸ್ವಯಂಚಾಲಿತ ಮಾಧ್ಯಮ ವಿಶ್ಲೇಷಣೆಯನ್ನು ಸಹಾಯಕ ಸೂಚನೆಯಾಗಿ ಮಾತ್ರ ಪರಿಗಣಿಸಿ; ಮೂಲವನ್ನು ಪರಿಶೀಲಿಸಿ.",
        "rec_audio_caution": "ತುರ್ತಾಗಿ ಹಣ ಅಥವಾ OTP ಕೇಳುವ ಕರೆ ಬಂದರೆ, ಕರೆ ಕಡಿತಗೊಳಿಸಿ ಅಧಿಕೃತ ಸಂಖ್ಯೆಗೆ ಮರಳಿ ಕರೆ ಮಾಡಿ.",
    },
    "ml": {
        "Low Risk": "കുറഞ്ഞ അപകടസാധ്യത",
        "Medium Risk": "മിതമായ അപകടസാധ്യത",
        "High Risk": "ഉയർന്ന അപകടസാധ്യത",
        "Critical Risk": "അതീവ ഗുരുതര അപകടസാധ്യത",
        "Inconclusive": "തീരുമാനത്തിലെത്താനായില്ല",
        "Likely reliable": "വിശ്വസനീയമാകാൻ സാധ്യതയുണ്ട്",
        "Potentially misleading": "തെറ്റിദ്ധരിപ്പിക്കാൻ സാധ്യതയുണ്ട്",
        "Contradicted by available evidence": "ലഭ്യമായ തെളിവുകൾക്ക് വിരുദ്ധമാണ്",
        "Insufficient evidence": "ആവശ്യത്തിന് തെളിവുകളില്ല",
        "Likely bona fide": "യഥാർത്ഥ ശബ്ദമാകാൻ സാധ്യതയുണ്ട്",
        "Potentially synthetic or manipulated": "കൃത്രിമമോ മാറ്റം വരുത്തിയതോ ആയ ശബ്ദമാകാൻ സാധ്യതയുണ്ട്",
        "Potentially manipulated": "മാറ്റം വരുത്തിയ മീഡിയയാകാൻ സാധ്യതയുണ്ട്",
        "No manipulation detected by this model": "ഈ മോഡലിൽ കൃത്രിമത്വം കണ്ടെത്തിയില്ല",
        "Supported": "പിന്തുണയ്ക്കുന്നു",
        "Contradicted": "വിരുദ്ധമാണ്",
        "Partially supported": "ഭാഗികമായി പിന്തുണയ്ക്കുന്നു",
        "unsupported_lang_notice": "ഈ ഉള്ളടക്കം പിന്തുണയ്ക്കാത്ത ഭാഷയിലാണ് ({lang}). കൃത്യത കുറയാം; ഇംഗ്ലീഷ്, തെലുങ്ക്, ഹിന്ദി, തമിഴ്, കന്നഡ അല്ലെങ്കിൽ മലയാളം ഉപയോഗിക്കുക.",
        "rec_verify_official": "അവകാശവാദമോ ഓഫറോ ഔദ്യോഗിക സ്ഥാപനത്തിന്റെയോ സർക്കാർ വെബ്സൈറ്റിലോ നേരിട്ട് പരിശോധിക്കുക.",
        "rec_never_pay": "സ്ഥിരീകരിക്കാത്ത UPI ഐഡികളിലേക്കോ സ്വകാര്യ അക്കൗണ്ടുകളിലേക്കോ രജിസ്ട്രേഷൻ ഫീസ് അയക്കരുത്.",
        "rec_no_otp": "സംശയാസ്പദമായ ലിങ്കുകളിലൂടെയോ കോളുകളിലൂടെയോ OTP, ബാങ്ക് PIN, പാസ്‌വേഡ് എന്നിവ പങ്കിടരുത്.",
        "rec_no_open_link": "സംശയാസ്പദമായ URL-കൾ തുറക്കരുത്; ഡൊമെയ്ൻ സ്പെല്ലിംഗ് ശ്രദ്ധാപൂർവ്വം പരിശോധിക്കുക.",
        "rec_report_cyber": "സൈബർ തട്ടിപ്പ് ശ്രദ്ധയിൽപ്പെട്ടാൽ ഉടൻ cybercrime.gov.in വഴിയോ 1930 നമ്പറിലോ റിപ്പോർട്ട് ചെയ്യുക.",
        "rec_qr_upi": "QR കോഡ് വഴി പണമടയ്ക്കുന്നതിന് മുമ്പ് സ്വീകർത്താവിന്റെ പേരും UPI ഐഡിയും ഉറപ്പുവരുത്തുക.",
        "rec_media_caution": "ഓട്ടോമേറ്റഡ് മീഡിയ വിശകലനത്തെ ഒരു സഹായക സൂചനയായി മാത്രം കാണുക; യഥാർത്ഥ ഉറവിടം പരിശോധിക്കുക.",
        "rec_audio_caution": "അടിയന്തിരമായി പണമോ OTP-യോ ആവശ്യപ്പെടുന്ന കോൾ വന്നാൽ കട്ട് ചെയ്ത് ഔദ്യോഗിക നമ്പറിൽ തിരികെ വിളിക്കുക.",
    },
}


def detect_language(text: str, override: Optional[str] = None) -> Dict[str, Any]:
    """Identify whether text is in en, te, hi, ta, kn, ml, or an unsupported language."""
    if override and override in SUPPORTED_LANGUAGES:
        return {
            "language": override,
            "confidence": 1.0,
            "is_supported": True,
            "method": "user_override",
            "unsupported_notice": None,
        }

    cleaned = (text or "").strip()
    if not cleaned:
        return {
            "language": "en",
            "confidence": 0.0,
            "is_supported": True,
            "method": "empty_default",
            "unsupported_notice": None,
        }

    # 1. Deterministic Unicode script counting for Indic languages
    script_counts: Dict[str, int] = {code: 0 for code in UNICODE_SCRIPT_RANGES}
    latin_count = 0
    for ch in cleaned:
        cp = ord(ch)
        if 0x0041 <= cp <= 0x007A:
            latin_count += 1
            continue
        for code, (start, end) in UNICODE_SCRIPT_RANGES.items():
            if start <= cp <= end:
                script_counts[code] += 1
                break

    best_indic = max(script_counts.items(), key=lambda item: item[1])
    total_alpha = latin_count + sum(script_counts.values())
    if best_indic[1] >= 3 and best_indic[1] >= latin_count * 0.25:
        conf = round(min(0.99, best_indic[1] / max(1, total_alpha) + 0.35), 4)
        return {
            "language": best_indic[0],
            "confidence": conf,
            "is_supported": True,
            "method": "unicode_script",
            "unsupported_notice": None,
        }

    # 2. Statistical language detection via langdetect
    try:
        candidates = detect_langs(cleaned)
        top = candidates[0]
        lang_code = top.lang
        conf = round(float(top.prob), 4)
        if lang_code in SUPPORTED_LANGUAGES:
            return {
                "language": lang_code,
                "confidence": conf,
                "is_supported": True,
                "method": "langdetect",
                "unsupported_notice": None,
            }
        # Short Latin cybersecurity snippets sometimes misclassify as related Latin languages
        if latin_count > 0 and conf < 0.75:
            return {
                "language": "en",
                "confidence": 0.6,
                "is_supported": True,
                "method": "latin_fallback",
                "unsupported_notice": None,
            }
        return {
            "language": lang_code,
            "confidence": conf,
            "is_supported": False,
            "method": "langdetect_unsupported",
            "unsupported_notice": TRANSLATIONS["en"]["unsupported_lang_notice"].format(lang=lang_code),
        }
    except LangDetectException:
        return {
            "language": "en",
            "confidence": 0.5,
            "is_supported": True,
            "method": "fallback",
            "unsupported_notice": None,
        }


def translate_key(key: str, lang: str, **kwargs: Any) -> str:
    table = TRANSLATIONS.get(lang, TRANSLATIONS["en"])
    val = table.get(key) or TRANSLATIONS["en"].get(key) or key
    return val.format(**kwargs) if kwargs else val


def localize_recommendations(rec_keys: List[str], lang: str) -> List[str]:
    return [translate_key(k, lang) for k in rec_keys]


# Localized structured summary templates (no fake English-under-other-language claims)
SUMMARY_TEMPLATES: Dict[str, Dict[str, str]] = {
    "en": {
        "risk_header": "Overall Risk: {risk_level}. Module verdict: {verdict}.",
        "prob_part": "Calibrated risk probability: {pct}%.",
        "indicators_part": "Key detected signals: {signals}.",
    },
    "te": {
        "risk_header": "మొత్తం ప్రమాద స్థాయి: {risk_level}. మాడ్యూల్ ఫలితం: {verdict}.",
        "prob_part": "క్యాలిబ్రేట్ చేసిన సంభావ్యత: {pct}%.",
        "indicators_part": "గుర్తించిన ముఖ్య సంకేతాలు: {signals}.",
    },
    "hi": {
        "risk_header": "कुल जोखिम स्तर: {risk_level}। मॉड्यूल निष्कर्ष: {verdict}।",
        "prob_part": "कैलिब्रेटेड संभावना: {pct}%।",
        "indicators_part": "मुख्य पहचाने गए संकेत: {signals}।",
    },
    "ta": {
        "risk_header": "மொத்த ஆபத்து நிலை: {risk_level}. தொகுதி முடிவு: {verdict}.",
        "prob_part": "கணிக்கப்பட்ட நிகழ்தகவு: {pct}%.",
        "indicators_part": "கண்டறியப்பட்ட முக்கிய அறிகுறிகள்: {signals}.",
    },
    "kn": {
        "risk_header": "ಒಟ್ಟಾರೆ ಅಪಾಯದ ಮಟ್ಟ: {risk_level}. ಮಾಡ್ಯೂಲ್ ಫಲಿತಾಂಶ: {verdict}.",
        "prob_part": "ಅಂದಾಜು ಸಂಭವನೀಯತೆ: {pct}%.",
        "indicators_part": "ಪತ್ತೆಯಾದ ಪ್ರಮುಖ ಸೂಚನೆಗಳು: {signals}.",
    },
    "ml": {
        "risk_header": "മൊത്തത്തിലുള്ള അപകട നില: {risk_level}. മൊഡ്യൂൾ ഫലം: {verdict}.",
        "prob_part": "കണക്കാക്കിയ സാധ്യത: {pct}%.",
        "indicators_part": "കണ്ടെത്തിയ പ്രധാന സൂചനകൾ: {signals}.",
    },
}


def build_localized_summary(
    lang: str,
    risk_level: str,
    verdict: str,
    probability: Optional[float],
    signals: List[str],
) -> str:
    tpl = SUMMARY_TEMPLATES.get(lang, SUMMARY_TEMPLATES["en"])
    loc_risk = translate_key(risk_level, lang)
    loc_verdict = translate_key(verdict, lang)
    parts = [tpl["risk_header"].format(risk_level=loc_risk, verdict=loc_verdict)]
    if probability is not None:
        parts.append(tpl["prob_part"].format(pct=round(probability * 100, 1)))
    if signals:
        parts.append(tpl["indicators_part"].format(signals="; ".join(signals[:5])))
    return " ".join(parts)
