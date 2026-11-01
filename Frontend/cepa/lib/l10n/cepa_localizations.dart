import 'package:flutter/material.dart';

enum CepaLanguage {
  english('English', 'en'),
  hindi('हिन्दी', 'hi'),
  marathi('मराठी', 'mr');

  const CepaLanguage(this.label, this.code);
  final String label;
  final String code;
}

abstract final class CepaLanguageStore {
  static final ValueNotifier<CepaLanguage> current = ValueNotifier(
    CepaLanguage.english,
  );
  static String get localeCode => current.value.code;
}

const _hi = <String, String>{
  'Home': 'होम',
  'History': 'इतिहास',
  'Camera': 'कैमरा',
  'Gas': 'गैस',
  'Profile': 'प्रोफ़ाइल',
  'Better onions. Brighter futures.': 'बेहतर प्याज़। उज्ज्वल भविष्य।',
  'Better\nonions.\nBrighter\nfutures.': 'बेहतर\nप्याज़।\nउज्ज्वल\nभविष्य।',
  'AI-powered quality assessment for transparent procurement.':
      'पारदर्शी खरीद के लिए AI आधारित गुणवत्ता मूल्यांकन।',
  'Username': 'उपयोगकर्ता नाम',
  'Password': 'पासवर्ड',
  'Preferred Language': 'पसंदीदा भाषा',
  'Log In': 'लॉग इन',
  'Incorrect username or password. Please try again.':
      'उपयोगकर्ता नाम या पासवर्ड गलत है। फिर से प्रयास करें।',
  'Farming fairer, together.': 'मिलकर निष्पक्ष खेती।',
  'HEALTHY ONIONS\nBRIGHTER FUTURES': 'स्वस्थ प्याज़\nउज्ज्वल भविष्य',
  'Check Your\nOnions with AI.': 'AI से अपने\nप्याज़ जाँचें।',
  'Scan and detect freshness\nin seconds.': 'कुछ ही सेकंड में ताज़गी\nजाँचें।',
  'Scan Onion': 'प्याज़ स्कैन करें',
  'This Week': 'इस सप्ताह',
  'Recent Inspections': 'हाल की जाँच',
  'View all →': 'सभी देखें →',
  'All': 'सभी',
  'Image Scan': 'इमेज स्कैन',
  'Gas Detection': 'गैस जाँच',
  'Fresh': 'ताज़ा',
  'Borderline': 'सीमांत',
  'Spoiled': 'खराब',
  'Inspection History': 'जाँच इतिहास',
  'Your past scans and gas analysis reports.':
      'आपके पुराने स्कैन और गैस विश्लेषण रिपोर्ट।',
  'Search by date or batch ID…': 'तारीख या बैच ID से खोजें…',
  'No inspections found': 'कोई जाँच नहीं मिली',
  'Try another date, batch ID, or filter.':
      'दूसरी तारीख, बैच ID या फ़िल्टर आज़माएँ।',
  'Clear all filters': 'सभी फ़िल्टर हटाएँ',
  'Capture Inspection': 'जाँच के लिए फोटो लें',
  'Capture a clear image of the onions for analysis.':
      'विश्लेषण के लिए प्याज़ की साफ़ तस्वीर लें।',
  'Place all onions in the frame\nMake sure the image is well lit':
      'सभी प्याज़ फ्रेम में रखें\nतस्वीर में पर्याप्त रोशनी रखें',
  'Gallery': 'गैलरी',
  'Scan': 'स्कैन',
  'Processing': 'प्रक्रिया जारी है',
  'Our AI is analyzing the image to assess freshness…':
      'हमारा AI ताज़गी जाँचने के लिए तस्वीर का विश्लेषण कर रहा है…',
  'Image pre-processing': 'तस्वीर की प्रारंभिक प्रक्रिया',
  'Detecting onions': 'प्याज़ पहचानना',
  'Analyzing individual onions': 'हर प्याज़ का विश्लेषण',
  'Identifying key indicators': 'मुख्य संकेतक पहचानना',
  'Estimating freshness score': 'ताज़गी स्कोर का अनुमान',
  'Analyzing quality grade': 'गुणवत्ता ग्रेड का विश्लेषण',
  'Almost there…': 'लगभग पूरा…',
  'This may take a few seconds.\nPlease don’t close the app.':
      'इसमें कुछ सेकंड लग सकते हैं।\nकृपया ऐप बंद न करें।',
  'Detected Onions': 'पहचाने गए प्याज़',
  'Selected Onion': 'चुना हुआ प्याज़',
  'Grade:': 'ग्रेड:',
  'Defects:': 'दोष:',
  'Size:': 'आकार:',
  'View Batch Results': 'बैच परिणाम देखें',
  'Batch Results': 'बैच परिणाम',
  'Analysis Complete!': 'विश्लेषण पूरा हुआ!',
  'Grade Distribution': 'ग्रेड वितरण',
  'Common Defects': 'सामान्य दोष',
  'Generate Report': 'रिपोर्ट बनाएँ',
  'Gas Sensor': 'गैस सेंसर',
  'Monitor onion freshness through real-time gas analysis.':
      'रीयल-टाइम गैस विश्लेषण से प्याज़ की ताज़गी पर नज़र रखें।',
  'Sensor Status': 'सेंसर स्थिति',
  'Ready': 'तैयार',
  'Simulating': 'सिम्युलेशन जारी',
  'Live Gas Readings': 'लाइव गैस रीडिंग',
  'Gas Response': 'गैस प्रतिक्रिया',
  'VOC Response': 'VOC प्रतिक्रिया',
  'NH3 Response': 'NH3 प्रतिक्रिया',
  'Temperature': 'तापमान',
  'Relative index': 'सापेक्ष सूचकांक',
  'Ambient': 'परिवेश',
  'Start Monitoring': 'निगरानी शुरू करें',
  'Stop Monitoring': 'निगरानी रोकें',
  'Bad Onion Detected': 'खराब प्याज़ मिला',
  'No Bad Onion Detected': 'खराब प्याज़ नहीं मिला',
  'Manage your account and app preferences.':
      'अपना खाता और ऐप प्राथमिकताएँ प्रबंधित करें।',
  'Account Information': 'खाता जानकारी',
  'Notifications': 'सूचनाएँ',
  'Language': 'भाषा',
  'Help & Support': 'सहायता और समर्थन',
  'About Cepa': 'Cepa के बारे में',
  'Log Out': 'लॉग आउट',
  'Save': 'सहेजें',
  'Cancel': 'रद्द करें',
  'Done': 'पूरा',
  'Name': 'नाम',
  'Email': 'ईमेल',
  'Organization': 'संगठन',
  'Analysis complete': 'विश्लेषण पूरा हुआ',
  'Sensor alerts': 'सेंसर अलर्ट',
  'Report reminders': 'रिपोर्ट रिमाइंडर',
  'Edit profile': 'प्रोफ़ाइल संपादित करें',
  'Update your name, email, etc.': 'अपना नाम, ईमेल आदि बदलें।',
  'Manage app notifications': 'ऐप सूचनाएँ प्रबंधित करें',
  'FAQs, support and feedback': 'सामान्य प्रश्न, सहायता और प्रतिक्रिया',
  'Could not capture the image.': 'तस्वीर नहीं ली जा सकी।',
  'Gallery is unavailable.': 'गैलरी उपलब्ध नहीं है।',
  'Capture or select an image first.': 'पहले तस्वीर लें या चुनें।',
  'Firebase connection will be enabled later.':
      'Firebase कनेक्शन बाद में सक्षम किया जाएगा।',
  '● Paused': '● रुका हुआ',
};

const _mr = <String, String>{
  'Home': 'मुख्यपृष्ठ',
  'History': 'इतिहास',
  'Camera': 'कॅमेरा',
  'Gas': 'गॅस',
  'Profile': 'प्रोफाइल',
  'Better onions. Brighter futures.': 'उत्तम कांदे. उज्ज्वल भविष्य.',
  'Better\nonions.\nBrighter\nfutures.': 'उत्तम\nकांदे.\nउज्ज्वल\nभविष्य.',
  'AI-powered quality assessment for transparent procurement.':
      'पारदर्शक खरेदीसाठी AI आधारित गुणवत्ता मूल्यांकन.',
  'Username': 'वापरकर्ता नाव',
  'Password': 'पासवर्ड',
  'Preferred Language': 'पसंतीची भाषा',
  'Log In': 'लॉग इन',
  'Incorrect username or password. Please try again.':
      'वापरकर्ता नाव किंवा पासवर्ड चुकीचा आहे. पुन्हा प्रयत्न करा.',
  'Farming fairer, together.': 'एकत्रितपणे अधिक न्याय्य शेती.',
  'HEALTHY ONIONS\nBRIGHTER FUTURES': 'निरोगी कांदे\nउज्ज्वल भविष्य',
  'Check Your\nOnions with AI.': 'AI ने तुमचे\nकांदे तपासा.',
  'Scan and detect freshness\nin seconds.': 'काही सेकंदांत ताजेपणा\nतपासा.',
  'Scan Onion': 'कांदा स्कॅन करा',
  'This Week': 'या आठवड्यात',
  'Recent Inspections': 'अलीकडील तपासण्या',
  'View all →': 'सर्व पहा →',
  'All': 'सर्व',
  'Image Scan': 'प्रतिमा स्कॅन',
  'Gas Detection': 'गॅस तपासणी',
  'Fresh': 'ताजे',
  'Borderline': 'सीमारेषेवर',
  'Spoiled': 'खराब',
  'Inspection History': 'तपासणी इतिहास',
  'Your past scans and gas analysis reports.':
      'तुमचे मागील स्कॅन आणि गॅस विश्लेषण अहवाल.',
  'Search by date or batch ID…': 'तारीख किंवा बॅच ID ने शोधा…',
  'No inspections found': 'तपासणी सापडली नाही',
  'Try another date, batch ID, or filter.':
      'दुसरी तारीख, बॅच ID किंवा फिल्टर वापरा.',
  'Clear all filters': 'सर्व फिल्टर काढा',
  'Capture Inspection': 'तपासणीसाठी छायाचित्र',
  'Capture a clear image of the onions for analysis.':
      'विश्लेषणासाठी कांद्यांचे स्पष्ट छायाचित्र घ्या.',
  'Place all onions in the frame\nMake sure the image is well lit':
      'सर्व कांदे फ्रेममध्ये ठेवा\nछायाचित्रात पुरेसा प्रकाश ठेवा',
  'Gallery': 'गॅलरी',
  'Scan': 'स्कॅन',
  'Processing': 'प्रक्रिया सुरू आहे',
  'Our AI is analyzing the image to assess freshness…':
      'आमचे AI ताजेपणा तपासण्यासाठी प्रतिमेचे विश्लेषण करत आहे…',
  'Image pre-processing': 'प्रतिमेची प्राथमिक प्रक्रिया',
  'Detecting onions': 'कांदे ओळखणे',
  'Analyzing individual onions': 'प्रत्येक कांद्याचे विश्लेषण',
  'Identifying key indicators': 'मुख्य संकेतक ओळखणे',
  'Estimating freshness score': 'ताजेपणा गुणांचा अंदाज',
  'Analyzing quality grade': 'गुणवत्ता श्रेणीचे विश्लेषण',
  'Almost there…': 'जवळपास पूर्ण…',
  'This may take a few seconds.\nPlease don’t close the app.':
      'यास काही सेकंद लागू शकतात.\nकृपया अॅप बंद करू नका.',
  'Detected Onions': 'ओळखलेले कांदे',
  'Selected Onion': 'निवडलेला कांदा',
  'Grade:': 'श्रेणी:',
  'Defects:': 'दोष:',
  'Size:': 'आकार:',
  'View Batch Results': 'बॅच निकाल पहा',
  'Batch Results': 'बॅच निकाल',
  'Analysis Complete!': 'विश्लेषण पूर्ण!',
  'Grade Distribution': 'श्रेणी वितरण',
  'Common Defects': 'सामान्य दोष',
  'Generate Report': 'अहवाल तयार करा',
  'Gas Sensor': 'गॅस सेन्सर',
  'Monitor onion freshness through real-time gas analysis.':
      'रिअल-टाइम गॅस विश्लेषणातून कांद्याच्या ताजेपणावर लक्ष ठेवा.',
  'Sensor Status': 'सेन्सर स्थिती',
  'Ready': 'तयार',
  'Simulating': 'अनुकरण सुरू',
  'Live Gas Readings': 'थेट गॅस रीडिंग',
  'Gas Response': 'गॅस प्रतिसाद',
  'VOC Response': 'VOC प्रतिसाद',
  'NH3 Response': 'NH3 प्रतिसाद',
  'Temperature': 'तापमान',
  'Relative index': 'सापेक्ष निर्देशांक',
  'Ambient': 'सभोवताल',
  'Start Monitoring': 'निरीक्षण सुरू करा',
  'Stop Monitoring': 'निरीक्षण थांबवा',
  'Bad Onion Detected': 'खराब कांदा आढळला',
  'No Bad Onion Detected': 'खराब कांदा आढळला नाही',
  'Manage your account and app preferences.':
      'तुमचे खाते आणि अॅप प्राधान्ये व्यवस्थापित करा.',
  'Account Information': 'खाते माहिती',
  'Notifications': 'सूचना',
  'Language': 'भाषा',
  'Help & Support': 'मदत आणि समर्थन',
  'About Cepa': 'Cepa विषयी',
  'Log Out': 'लॉग आउट',
  'Save': 'जतन करा',
  'Cancel': 'रद्द करा',
  'Done': 'पूर्ण',
  'Name': 'नाव',
  'Email': 'ईमेल',
  'Organization': 'संस्था',
  'Analysis complete': 'विश्लेषण पूर्ण',
  'Sensor alerts': 'सेन्सर सूचना',
  'Report reminders': 'अहवाल स्मरणपत्रे',
  'Edit profile': 'प्रोफाइल संपादित करा',
  'Update your name, email, etc.': 'तुमचे नाव, ईमेल इत्यादी बदला.',
  'Manage app notifications': 'अॅप सूचना व्यवस्थापित करा',
  'FAQs, support and feedback': 'सामान्य प्रश्न, मदत आणि अभिप्राय',
  'Could not capture the image.': 'प्रतिमा घेता आली नाही.',
  'Gallery is unavailable.': 'गॅलरी उपलब्ध नाही.',
  'Capture or select an image first.': 'प्रथम प्रतिमा घ्या किंवा निवडा.',
  'Firebase connection will be enabled later.':
      'Firebase जोडणी नंतर सक्षम केली जाईल.',
  '● Paused': '● थांबलेले',
};

String tr(String english) => switch (CepaLanguageStore.current.value) {
  CepaLanguage.english => english,
  CepaLanguage.hindi => _hi[english] ?? english,
  CepaLanguage.marathi => _mr[english] ?? english,
};

String formatInspectionTime(DateTime value) {
  const en = [
    'Jan',
    'Feb',
    'Mar',
    'Apr',
    'May',
    'Jun',
    'Jul',
    'Aug',
    'Sep',
    'Oct',
    'Nov',
    'Dec',
  ];
  const hi = [
    'जन',
    'फ़र',
    'मार्च',
    'अप्रै',
    'मई',
    'जून',
    'जुल',
    'अग',
    'सित',
    'अक्त',
    'नव',
    'दिस',
  ];
  const mr = [
    'जाने',
    'फेब्रु',
    'मार्च',
    'एप्रि',
    'मे',
    'जून',
    'जुलै',
    'ऑग',
    'सप्टें',
    'ऑक्टो',
    'नोव्हें',
    'डिसें',
  ];
  final months = switch (CepaLanguageStore.current.value) {
    CepaLanguage.english => en,
    CepaLanguage.hindi => hi,
    CepaLanguage.marathi => mr,
  };
  final hour = value.hour % 12 == 0 ? 12 : value.hour % 12;
  final minute = value.minute.toString().padLeft(2, '0');
  final period = value.hour < 12 ? 'AM' : 'PM';
  return '${value.day} ${months[value.month - 1]} ${value.year}, $hour:$minute $period';
}
