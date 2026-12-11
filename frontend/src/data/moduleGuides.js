export const MODULE_GUIDES = {
  fakeNews: {
    title: 'About Fake News & Misinformation Detection',
    subtitle: 'Understand how misleading claims spread and how AI + evidence lookup evaluate text before you share it.',
    whatIs:
      'Fake news is fabricated or deliberately misleading content presented as real journalism or urgent public alerts. Misinformation is false or inaccurate information shared without verified proof, while disinformation is created intentionally to deceive readers. Forwarded WhatsApp messages, edited headlines, and viral health or financial rumors are common examples.',
    whyImportant:
      'Viral rumors on messaging apps and social platforms spread faster than official corrections, leading to panic, unsafe health decisions, reputational harm, and financial loss. Checking claims before forwarding stops harmful chains.',
    howItWorks:
      'The backend detects the text language across six supported languages, extracts TF-IDF and trained classifier features (with multilingual NLP fallback where configured), computes SHAP/LIME-style token importance indicators, and compares claims against indexed fact-checking knowledge.',
    howToUse: {
      steps: [
        'Paste a news article, headline, WhatsApp forward, or social media post into the text box (minimum 10 characters), or speak using the microphone.',
        'Alternatively, click Browse / Upload to analyze a .txt, .md, or .csv document.',
        'Optionally select the input language manually if auto-detection needs guidance.',
        'Click Analyze Content and review both the Risk Summary and supporting or contradicting indicators.',
      ],
      formats: 'Text input (10+ characters), voice transcription, or .txt / .md / .csv file upload.',
    },
    example: {
      label: 'Example Forwarded Health Claim',
      value:
        'Scientists confirm that drinking hot water every morning completely prevents all viral infections. Share this information with everyone immediately.',
      note: 'Click Try Example to copy this sample claim into the input box. You must still click the submit button to run analysis.',
      actionLabel: 'Try Example',
    },
    understandingResults: {
      levels: [
        'Low Risk / Likely Reliable: Few sensational cues; language appears measured, though independent verification is still advised.',
        'Medium / Potentially Misleading: Contains exaggerated urgency, unverified claims, or emotional framing common in viral forwards.',
        'High or Critical / Contradicted by Available Evidence: Strong linguistic deception patterns or matches known false-claim signatures.',
        'Inconclusive / Insufficient Evidence: Too short or lacks decisive patterns; treat as unverified.',
      ],
      note: 'Important distinction: Machine learning classification measures linguistic and claim risk signals. An AI prediction is NOT automatic factual proof.',
    },
    safetyTips: [
      'Check whether the original story is reported by credible journalism outlets or official health/government agencies.',
      'Be cautious of messages containing "forward to everyone immediately" or "doctors hide this secret".',
      'Cross-verify shocking claims on the Fact-Checking module before reposting in family or college groups.',
    ],
  },

  deepfakeAudio: {
    title: 'About Deepfake Audio Detection',
    subtitle: 'Learn how synthetic voice cloning works and how acoustic spectral analysis detects manipulated speech.',
    whatIs:
      'Deepfake audio is speech generated or altered using artificial intelligence voice-cloning or text-to-speech synthesis. Attackers can clone a short clip of a family member, executive, or teacher to create realistic-sounding phone calls or voice notes.',
    whyImportant:
      'Voice-cloning scams frequently target families with urgent fake emergencies ("I am stuck, send money right now") or impersonate managers to authorize fraudulent transfers.',
    howItWorks:
      'After normalizing sample rate and trimming long silences, the backend computes Mel-Frequency Cepstral Coefficients (MFCCs), spectral flatness, pitch stability, and waveform energy patterns, then evaluates them using the trained audio classifier and background job pipeline.',
    howToUse: {
      steps: [
        'Download or export the suspicious voice note or recording to your device.',
        'Choose an audio file matching the backend formats listed below and inspect the waveform playback preview.',
        'Click Analyze Audio to launch background acoustic processing and view live stage progress.',
        'Inspect the acoustic feature signals and model confidence score once processing completes.',
      ],
      formats: 'Supported formats: .wav, .mp3, .ogg, .flac, .m4a, .webm (maximum file size: 25 MB).',
    },
    example: {
      label: 'Illustrative Voice-Cloning Scam Scenario',
      value:
        'Scenario: "A person receives a short WhatsApp voice message that sounds exactly like their relative asking for urgent hospital or bail money via UPI, while refusing a live video call."',
      note: 'Because synthetic voice samples depend on real uploaded recordings, upload a .wav or .mp3 voice clip from your device to run genuine acoustic inspection.',
      actionLabel: null,
    },
    understandingResults: {
      levels: [
        'Low Risk / Likely Bona Fide: Acoustic transitions, breathing, and spectral harmonics align closely with natural human speech.',
        'Medium or High / Potentially Synthetic or Manipulated: Unusual spectral smoothing, unnatural pitch steadiness, or vocoder artifacts detected.',
        'Inconclusive: Short clip duration, heavy compression, or background noise prevents reliable certainty.',
      ],
      note: 'Microphone speech transcription (dictating text) and deepfake audio inspection are separate tools. Never rely solely on an automated score during an urgent money request.',
    },
    safetyTips: [
      'Hang up and call your family member back using their saved phone number or start a live video call.',
      'Agree on a private family verification question that cannot be guessed from social media.',
      'Never transfer money or share OTPs based purely on an urgent voice note.',
    ],
  },

  scamLinks: {
    title: 'About Scam Links & Phishing URL Detection',
    subtitle: 'See how deceptive web addresses mimic real brands and how safe server-side inspection flags risky links.',
    whatIs:
      'Phishing is a cyberattack where criminals send fake emails, SMS messages, or links leading to lookalike login or payment pages designed to steal passwords, bank details, or OTPs. A malicious URL often hides inside shortened links, misspelled brand domains, or extra subdomains.',
    whyImportant:
      'Clicking a single deceptive link can expose college accounts, banking credentials, or trigger fake UPI payment approvals before a user notices the wrong web address.',
    howItWorks:
      'Without ever opening or executing the target webpage in your browser, the backend analyzes URL length, subdomain depth, IP-address usage, HTTPS validity, brand impersonation similarity, special-character obfuscation, and SSRF-safe threat rules.',
    howToUse: {
      steps: [
        'Copy the suspicious link from an email, SMS, or WhatsApp message without opening it in a browser.',
        'Paste the full URL (including http:// or https://) into the URL field, or dictate clearly via voice input.',
        'Click Check URL to evaluate structural risk indicators and phishing classification.',
        'Review each flagged URL signal and recommended safety steps before taking action.',
      ],
      formats: 'Full HTTP/HTTPS web links or domain URLs pasted directly into the URL box.',
    },
    example: {
      label: 'Illustrative Phishing Pattern Example (Non-functional Demo URL)',
      value: 'http://secure-account-verify-example.com/login',
      note: 'Illustrative example only — this uses reserved example.com and is NOT a confirmed live malicious site. Click Try Example to populate the URL input without auto-scanning.',
      actionLabel: 'Try Example',
    },
    understandingResults: {
      levels: [
        'Low Risk: Standard domain structure without obvious impersonation or obfuscation patterns (still verify the sender).',
        'Medium Risk: Uncommon domain structure, missing HTTPS, or suspicious keywords such as verify, urgent, or reward.',
        'High / Critical Risk: Multiple phishing indicators such as brand spoofing, insecure credential paths, IP hosts, or threat intelligence matches.',
      ],
      note: 'A Low Risk structural score does not guarantee a site is trustworthy if an unknown stranger sent it. Never log in through unexpected message links.',
    },
    safetyTips: [
      'Inspect the root domain right before the first single slash (for example, login.bank-verify.com is NOT bank.com).',
      'Navigate to banks, scholarships, and government portals by typing the official address directly or using bookmarks.',
      'Avoid entering passwords or card details on plain http:// pages.',
    ],
  },

  deepfakeImage: {
    title: 'About Deepfake & Manipulated Image Detection',
    subtitle: 'Learn how synthetic faces and edited photos are created and how visual forensics evaluate uploaded images.',
    whatIs:
      'A deepfake or AI-generated image is a photograph created or altered using generative models or face-swapping software. Common techniques include swapping a public figure’s face onto another body, fabricating fake protest/disaster photos, or editing documents and certificates.',
    whyImportant:
      'Manipulated photographs power fake celebrity endorsements, misinformation campaigns, fake ID verification attempts, and impersonation scams on social media.',
    howItWorks:
      'The backend validates image file headers, extracts visual texture, frequency artifacts, compression inconsistencies, and facial region cues, then passes preprocessed features to the image forensic model in a background job.',
    howToUse: {
      steps: [
        'Click Browse Photos to select an image from your computer or phone, or click Try Example to load the safe labeled demonstration test sample.',
        'Confirm the image preview appears properly inside the upload box.',
        'Click Analyze Image to start background forensic inspection and track live stages.',
        'Inspect the verdict badge, confidence level, and extracted visual cues.',
      ],
      formats: 'Supported formats: .jpg, .jpeg, .png, .webp, .bmp (maximum file size: 15 MB).',
    },
    example: {
      label: 'Safe Demonstration Scenario & Test Image',
      value:
        'Scenario: "A viral social media post shows an image of a famous person apparently holding a banner promoting an unknown cryptocurrency or cash giveaway they never announced."',
      note: 'Click Try Example to load our watermarked synthetic test card (demo-portrait-sample.png) into the uploader. It is safe and clearly labeled for testing.',
      actionLabel: 'Try Example',
    },
    understandingResults: {
      levels: [
        'No Manipulation Detected / Low Risk: No strong synthetic generation or splicing anomalies detected by the current model.',
        'Potentially Manipulated / Medium-High Risk: Texture anomalies, unusual edge blending, or frequency patterns consistent with manipulation.',
        'Inconclusive: Heavy social-media re-compression, small resolution, or non-photographic graphics limit reliable classification.',
      ],
      note: 'Ordinary photo cropping, brightness filters, or social-media compression can also trigger edge/noise changes. Treat model output as an indicator alongside source context.',
    },
    safetyTips: [
      'Check whether reputable news sources published the same photograph with proper date and location context.',
      'Look closely for mismatched shadows, blurred hairlines, distorted text, or unusual fingers/accessories.',
      'Never invest money or trust giveaways based solely on a screenshot or celebrity photo.',
    ],
  },

  deepfakeVideo: {
    title: 'About Deepfake Video Detection',
    subtitle: 'Understand facial reenactment and lip-sync tampering and how sampled frame analysis checks video clips.',
    whatIs:
      'A deepfake video uses deep learning to replace someone’s face, alter lip movements to match fabricated audio, or animate a still photograph so a person appears to say words they never spoke.',
    whyImportant:
      'Fake announcement videos, fabricated election clips, and impersonated video calls can deceive thousands of viewers rapidly and pressure victims in live or recorded financial scams.',
    howItWorks:
      'To balance forensic accuracy and speed, the backend samples up to 24 representative frames from the uploaded clip, runs face detection where faces appear, checks spatial manipulation artifacts across frames, and evaluates temporal consistency across sampled sequences.',
    howToUse: {
      steps: [
        'Select a video file from your device matching the supported formats and size limit below.',
        'Wait for the local video player preview to confirm the clip loaded cleanly.',
        'Click Analyze Video to start background processing (progress updates automatically as frames are evaluated).',
        'Review frame-level indicators, temporal variance notes, and final classification.',
      ],
      formats:
        'Supported formats: .mp4, .avi, .mov, .mkv, .webm (max 60 MB, up to 24 representative frames analyzed, 45s backend timeout safeguard).',
    },
    example: {
      label: 'Illustrative Manipulated Public Announcement Scenario',
      value:
        'Scenario: "A short 20-second video circulating online appears to show a university director or government official announcing an urgent cash scholarship fee deadline with slightly unnatural blinking and lip sync."',
      note: 'Upload an .mp4 or .webm video clip under 60 MB from your device to test frame sampling and temporal analysis.',
      actionLabel: null,
    },
    understandingResults: {
      levels: [
        'No Manipulation Detected by This Model: Sampled frames show natural facial transitions and consistent temporal features.',
        'Potentially Manipulated: Multiple sampled frames exhibit face-boundary artifacts or irregular frame-to-frame consistency.',
        'Inconclusive: Low video quality, missing clear faces, or heavy re-encoding prevents confident determination.',
      ],
      note: 'Normal video editing (cuts, subtitles, color grading) is not deepfake manipulation. Always verify public announcements on official institutional channels.',
    },
    safetyTips: [
      'Cross-check urgent public announcements directly on official university, company, or government websites.',
      'Watch for unnatural skin smoothing around the mouth, flickering glasses, or audio-lip mismatch.',
      'Trim very long recordings to the suspicious 10–30 second segment so uploads remain well under 60 MB.',
    ],
  },

  qrScanner: {
    title: 'About QR Code Scam Scanner',
    subtitle: 'Decode hidden web links and UPI payment requests safely before opening or paying.',
    whatIs:
      'A QR (Quick Response) code stores text such as a website URL or a UPI payment address inside a machine-readable square matrix. Scammers abuse QR codes because humans cannot read the encoded destination by sight—replacing genuine payment stickers or embedding phishing links in flyers.',
    whyImportant:
      'Remember a critical rule: scanning a QR code ONLY pays money out or opens a link; you NEVER scan a QR code and enter your UPI PIN to receive money or claim a prize.',
    howItWorks:
      'The backend decodes the uploaded or camera-captured QR image using OpenCV/pyzbar without redirecting you. If a URL is found, it routes the URL through the Scam Link Detection engine; if a upi:// payment URI is found, it parses payee VPA, recipient name, and requested amount with payment warnings.',
    howToUse: {
      steps: [
        'Upload a QR image via Browse Photos, capture one using the camera scanner, or click Try Example to load the safe sample QR code.',
        'Preview the QR code image on screen to ensure it is crisp and unobstructed.',
        'Click Scan & Analyze QR Code to decode the hidden text safely on the server.',
        'Read the decoded destination, risk level, and UPI recipient details carefully before taking any action.',
      ],
      formats: 'Supported formats: .jpg, .jpeg, .png, .webp, .bmp images or live device camera frame capture.',
    },
    example: {
      label: 'Safe Official Demonstration QR Sample',
      value: 'Encoded Destination: https://cybercrime.gov.in/ (Official National Cyber Crime Reporting Portal URL)',
      note: 'Click Try Example to load demo-safe-qr.png into the scanner. You can inspect the decoded destination safely without being redirected.',
      actionLabel: 'Try Example',
    },
    understandingResults: {
      levels: [
        'Safe / Low Risk: Decoded destination uses a clean official or benign structure with no phishing signals detected.',
        'Medium / High / Critical Risk: Embedded URL triggers phishing patterns, suspicious domains, or shorteners hiding final redirects.',
        'UPI Payment URI Detected: Shows exact payee address (pa), merchant/person name (pn), and amount (am) so you can confirm who receives funds.',
      ],
      note: 'A QR code being readable does NOT mean it is safe. Never approve a payment PIN screen if someone told you scanning the QR would credit money to your bank.',
    },
    safetyTips: [
      'Never enter your UPI PIN or scan a QR code to "receive" a refund, OLX/marketplace payment, or lottery prize.',
      'Check shop counter stickers for signs that a fraudster pasted a second QR sticker on top of the original.',
      'Inspect the decoded domain name carefully before visiting any QR-linked webpage.',
    ],
  },

  factCheck: {
    title: 'About AI Fact-Checking with Evidence',
    subtitle: 'Compare viral claims against trusted institutional references and clearly separate verified facts from unverified rumors.',
    whatIs:
      'Fact-checking is the systematic process of verifying public statements, viral screenshots, scholarship promises, or policy rumors against authoritative primary sources such as government portals, university notices, and established news/fact-check archives.',
    whyImportant:
      'Scammers frequently pair believable half-truths (like real government scheme names) with fake registration links to harvest student data or application fees.',
    howItWorks:
      'The backend extracts the central claim, embeds it into a retrieval index using Sentence Transformers / vector similarity over the verified local knowledge base (and configured trusted search if enabled), and compares supporting versus contradicting evidence.',
    howToUse: {
      steps: [
        'Enter the specific claim you want verified (minimum 8 characters), or use the microphone button to speak the claim.',
        'Click Verify Claim to search matching trusted references and evaluate consistency.',
        'Examine the Verification Status badge along with listed source titles, URLs, and dates.',
        'If live external search is disabled or insufficient records match, check the official portal directly.',
      ],
      formats: 'Plain text claim statement (8+ characters) or microphone speech input.',
    },
    example: {
      label: 'Example Scholarship / Scheme Claim',
      value:
        'The government is providing free laptops to every college student who registers through this unknown website.',
      note: 'Click Try Example to populate the claim field without running verification automatically.',
      actionLabel: 'Try Example',
    },
    understandingResults: {
      levels: [
        'Supported: Authoritative source evidence matches and confirms the core claim.',
        'Contradicted: Official policies or verified records directly refute the claim.',
        'Partially Supported: Some real program exists, but key details (fees, universal eligibility, unknown URL) are inaccurate.',
        'Insufficient Evidence / Unverified: Not enough indexed evidence or live search unavailable — do NOT assume the claim is true.',
      ],
      note: 'Digital Trust AI never fabricates URLs, quotations, or fake references. When external evidence is absent, results are transparently marked Unverified / Insufficient Evidence.',
    },
    safetyTips: [
      'Real government student schemes are hosted on official domains (such as .gov.in or .nic.in), never random blogspot or unknown websites.',
      'Verify university exam and scholarship notices through your college portal directly.',
      'Be skeptical of deadlines saying "apply within 2 hours or lose your free laptop/grant".',
    ],
  },

  studentShield: {
    title: 'About StudentShield AI — Internship, Job & Academic Scam Protection',
    subtitle: 'Designed specifically for B.Tech students, fresh graduates, and scholarship applicants to spot fake offers early.',
    whatIs:
      'StudentShield AI analyzes recruitment messages, internship offer letters, campus placement forwards, hall-ticket links, and scholarship alerts. Fraudsters exploit students by impersonating companies like Google, Microsoft, or TCS and demanding "training charges", "certificate fees", or "refundable security deposits".',
    whyImportant:
      'Students eager for first internships or off-campus placements are prime targets for registration-fee fraud, fake certificates, identity theft (Aadhaar/PAN harvesting), and credential phishing.',
    howItWorks:
      'The backend runs a specialized scam indicator detector evaluating fee/deposit keywords, unrealistic guaranteed-placement or stipend claims, generic free-email sender domains (gmail.com claiming to be corporate HR), suspicious links, and optional offer-letter screenshot inspection via Browse Photos.',
    howToUse: {
      steps: [
        'Paste the internship offer, job message, scholarship notice, or exam link text into the box (or speak via microphone).',
        'Optionally click Browse Photos to attach a screenshot of the offer letter, WhatsApp message, or email (.jpg, .jpeg, .png, .webp).',
        'Click Analyze Offer / Message to inspect risk indicators and safety guidance.',
        'If suspicious, pause payment immediately and verify on the company’s official careers page.',
      ],
      formats: 'Text message/email content plus optional image screenshot (.jpg, .jpeg, .png, .webp).',
    },
    example: {
      label: 'Example Fake Internship & Registration Fee Scam',
      value:
        'Congratulations! You have been selected for a Google internship. Pay Rs. 999 as a registration fee to confirm your position.',
      note: 'Click Try Example to fill this common student scam pattern into StudentShield AI without submitting automatically.',
      actionLabel: 'Try Example',
    },
    understandingResults: {
      levels: [
        'Low Risk: Language matches transparent application procedures without advance fees or pressure tactics (still confirm official domain emails).',
        'Medium Risk: Vague selection process, rushed deadlines, or unverified third-party links requiring closer verification.',
        'High / Critical Risk: Advance fee / security deposit requests, famous company impersonation from personal emails, or suspicious payment links.',
      ],
      note: 'Legitimate internships and reputable tech companies (such as Google, Microsoft, or TCS) NEVER charge students registration fees, laptop deposits, or training fees to grant an internship.',
    },
    safetyTips: [
      'Never pay a fee to receive an internship offer letter, certificate, or job interview.',
      'Verify HR email addresses: genuine recruiters write from official corporate domains (e.g., @company.com), not @gmail.com.',
      'Confirm exam results and hall tickets only on your official university domain or college Training & Placement cell noticeboard.',
    ],
  },

  assistant: {
    title: 'About AI Scam Awareness Assistant',
    subtitle: 'Interactive multilingual cybersecurity guidance covering internships, OTP fraud, phishing, and official reporting.',
    whatIs:
      'The Scam Awareness Assistant is a beginner-friendly educational chatbot backed by a verified digital safety knowledge base. You can ask questions in plain English or five Indian languages, attach screenshots with Browse Photos, or speak using the microphone.',
    whyImportant:
      'During stressful situations—such as receiving a threatening call, an OTP demand, or an urgent scholarship message—clear step-by-step advice prevents rushed mistakes.',
    howItWorks:
      'Your question is matched against curated cybersecurity playbooks and safety checklists using RAG retrieval (plus configured LLM enhancement where enabled), producing actionable steps and official government helpline links without pretending to be a police officer.',
    howToUse: {
      steps: [
        'Type your question in the chat bar, click one of the starter questions below, or use the microphone button.',
        'Optionally attach a suspicious message screenshot via Browse Photos before sending.',
        'Read the structured precautions and recommended official reporting portals.',
        'Always follow up suspicious financial fraud immediately via official helpline 1930 or cybercrime.gov.in.',
      ],
      formats: 'Text questions, voice input, and optional screenshots (.jpg, .jpeg, .png, .webp).',
    },
    example: {
      label: 'Starter Questions for First-Time Users',
      questions: [
        'Is this internship offer genuine?',
        'How can I identify a phishing message?',
        'Someone is asking me to pay money for a job. What should I do?',
        'How do I report online fraud?',
      ],
      note: 'Click Try Example to populate a starter question into the message box, or click any quick prompt inside the chat panel.',
      actionLabel: 'Try Example',
    },
    understandingResults: {
      levels: [
        'Guidance Responses: Practical checklists explaining scam warning signs and immediate containment steps.',
        'Official Resource Links: Direct links to verified public portals such as https://cybercrime.gov.in/ when applicable.',
        'Privacy Notice: Conversations are advisory guidance and not official legal or law-enforcement filings.',
      ],
      note: 'This assistant teaches digital safety precautions and does not impersonate government or police authorities.',
    },
    safetyTips: [
      'Never share your bank OTP, PIN, CVV, or screen-sharing access (AnyDesk/TeamViewer) with any caller.',
      'If money was already debited fraudulently in India, call 1930 immediately and report on cybercrime.gov.in.',
      'Do not enter sensitive personal passwords or Aadhaar numbers directly into public chat queries.',
    ],
  },

  community: {
    title: 'About Community Scam Reporting',
    subtitle: 'Help protect fellow students and citizens by responsibly reporting suspicious links, calls, and fraudulent offers.',
    whatIs:
      'Community Reporting allows registered users to document suspicious websites, fake internship drives, scholarship scams, and misleading messages into a shared awareness ledger while keeping personal reporter details private.',
    whyImportant:
      'New scam domains and WhatsApp numbers rotate every week. Early reports help warn other users and identify emerging campus or financial scam trends.',
    howItWorks:
      'Signed-in users submit category, summary title, masked or relevant entity indicator, description, and optional screenshot evidence. Reports enter a review lifecycle in MySQL, and aggregated trends update in the Dashboard.',
    howToUse: {
      steps: [
        'Log in first (reporting requires an authenticated account to prevent automated spam).',
        'Choose the matching Scam Category, write a clear title, and enter the suspicious domain/entity (avoid typing private personal phone numbers of bystanders).',
        'Describe how the scam operated and optionally attach a redacted screenshot via Browse Photos.',
        'Click Submit Report and monitor moderation status in the community list.',
      ],
      formats: 'Structured report form + optional screenshot evidence (.jpg, .jpeg, .png, .webp).',
    },
    example: {
      label: 'Example Community Scam Report',
      value: {
        category: 'scholarship_scam',
        title: 'Fake National Laptop Scholarship Registration Fee Link',
        entity: 'http://scholarship-fee-example.com',
        description:
          'Forwarded message claiming every student gets a free laptop after paying Rs. 499 processing fee through an unofficial domain.',
      },
      note: 'Click Try Example to pre-fill the report fields with this sample report. Nothing is submitted until you click Submit Report.',
      actionLabel: 'Try Example',
    },
    understandingResults: {
      levels: [
        'Pending review: Newly submitted report awaiting moderator inspection.',
        'Under investigation: Actively being cross-checked against known indicators and community signals.',
        'Confirmed: Verified scam pattern added to trend tracking.',
        'Rejected / Resolved: Closed due to insufficient detail, benign confirmation, or completed takedown/action.',
      ],
      note: 'Public disclaimer: Community-submitted reports represent user alerts until confirmed through moderation and must NOT automatically be treated as verified facts.',
    },
    safetyTips: [
      'Blur or crop out your own phone number, bank account details, and home address before attaching screenshots.',
      'Do not upload private recordings or personal PII belonging to uninvolved individuals.',
      'For financial loss, always file an official police/cybercrime report in addition to community awareness.',
    ],
  },

  dashboard: {
    title: 'About the Live Security Dashboard',
    subtitle: 'Monitor real MySQL database health, personal/global scan activity, module distribution, and trained AI model metrics.',
    whatIs:
      'The Dashboard provides a real-time operational overview powered directly by your MySQL database (digital_trust_db) and backend model registry. It displays truthful connectivity status alongside actual recorded scan statistics and model metrics.',
    whyImportant:
      'Real-time visibility helps users track what types of scams are being checked most often and confirms transparently when the backend database or trained models are connected versus unavailable.',
    howItWorks:
      'When MySQL is connected, the backend queries user totals, recorded scan history counts, community report trends, risk breakdown, and saved model evaluation rows (accuracy, precision, recall, F1). When MySQL is unreachable, a clear diagnostic banner explains the exact issue.',
    howToUse: {
      steps: [
        'Check the MySQL Database Status banner at the top first (Connected, Disconnected, or Checking connection).',
        'Review overall totals across Total Scans, High/Critical Alerts, Registered Users, and Community Reports.',
        'Inspect the Module Usage Bar Chart and Risk Distribution Pie Chart generated from real stored rows.',
        'Scroll down to review AI Model Training Status metrics or jump directly into any module via Quick Actions.',
      ],
      formats: 'Live dashboard fed by GET /api/dashboard/stats, GET /api/database/health, and GET /api/models/status.',
    },
    example: {
      label: 'Truthful Telemetry Standard',
      value:
        'All numbers shown on this page come strictly from MySQL tables (scans, users, scam_reports, model_training_records). If no scans have run yet, charts cleanly display zero or empty-state messages rather than fake numbers.',
      note: 'If MySQL shows Disconnected on Render, configure your cloud MySQL environment variables to restore live statistics.',
      actionLabel: null,
    },
    understandingResults: {
      levels: [
        'Connected (Green): Backend successfully connected to MySQL and verified required schema tables.',
        'Checking connection (Blue): Active health check request is in progress.',
        'Disconnected (Red): Backend cannot reach the configured MySQL host or credentials/SSL failed — exact server diagnostic is displayed.',
      ],
      note: 'Digital Trust AI never hides a database outage behind dummy numbers or silent SQLite fallbacks.',
    },
    safetyTips: [
      'Always verify database status is Connected before relying on persistent scan history or submitting reports.',
      'Sign in to save personal scan entries directly under your own account.',
      'Check the AI Model Training Status table to confirm which detection models are actively loaded.',
    ],
  },

  history: {
    title: 'About Personal Scan History',
    subtitle: 'Review your past analyses, risk classifications, and timestamps securely saved under your account.',
    whatIs:
      'Scan History stores a chronological log of text, link, media, QR, fact-check, and StudentShield checks performed while you are signed in to Digital Trust AI.',
    whyImportant:
      'Keeping a timestamped record lets you revisit earlier URL checks, compare suspicious forward alerts, or remove entries you no longer want stored.',
    howItWorks:
      'When an authenticated user runs any detection module, the backend commits a summary record, risk level, confidence, and timestamp into MySQL. Only your authenticated session can query or delete your saved history.',
    howToUse: {
      steps: [
        'Ensure the MySQL Database Status banner above shows Connected, and sign in to your account.',
        'Run analyses across any detection module while signed in so results persist to your account.',
        'Return to Scan History to review Module, Content Summary, Risk Level badge, and Date.',
        'Use the Delete action icon on any row if you wish to remove an individual record.',
      ],
      formats: 'Protected per-user MySQL scan log accessible when authenticated.',
    },
    example: {
      label: 'Privacy & Access Control Notice',
      value:
        'Each user’s scan history is isolated using JWT bearer authentication and database user_id filtering. Unauthenticated guests are prompted to sign in before history loads.',
      note: 'Delete any entry anytime using the trash button in the table Actions column.',
      actionLabel: null,
    },
    understandingResults: {
      levels: [
        'Risk Badges (Low, Medium, High, Critical, Inconclusive): Reflect the stored classification returned at scan time.',
        'Timestamp: UTC/local formatted timestamp showing exactly when the scan was executed.',
        'Summary Column: Concise excerpt or filename identifying the scanned item without exposing raw sensitive uploads publicly.',
      ],
      note: 'Historical risk ratings reflect the evidence and model state available when the scan ran.',
    },
    safetyTips: [
      'Log out on shared college lab computers so other users cannot inspect your saved history.',
      'Delete sensitive personal check entries once you have saved what you need.',
      'Re-run old URL scans if you plan to revisit a website weeks later, as phishing domains change over time.',
    ],
  },
};
