// Bilingual strings. Bangla is the default; English is one tap away.
import { storage } from './store.js';

const STRINGS = {
  bn: {
    skip: 'মূল অংশে যান',
    brand: 'কৃষি বন্ধু AI',
    tagline: 'নাসার তথ্যে ফসলের পরামর্শ',
    footerHelp: 'কৃষি কল সেন্টার',
    footerNote: 'নাসা POWER, GPM, SMAP ও MODIS-এর জলবায়ু তথ্য ব্যবহার করে তৈরি। পরামর্শগুলো পরিকল্পনার সহায়তার জন্য — চূড়ান্ত সিদ্ধান্তের আগে উপজেলা কৃষি কর্মকর্তার সাথে মিলিয়ে নিন।',
    nav_home: 'হোম', nav_advisor: 'পরামর্শ', nav_map: 'মানচিত্র', nav_calc: 'সেচ হিসাব', nav_farms: 'আমার জমি', nav_about: 'নাসা তথ্য',
    login: 'লগইন', signup: 'অ্যাকাউন্ট খুলুন', logout: 'লগআউট', account: 'আমার অ্যাকাউন্ট',
    back: 'পেছনে', next: 'পরের ধাপ', cancel: 'বাতিল', save: 'সংরক্ষণ', delete: 'মুছে ফেলুন', edit: 'সম্পাদনা', close: 'বন্ধ',
    loading: 'লোড হচ্ছে…', retry: 'আবার চেষ্টা করুন',
    networkError: 'ইন্টারনেট সংযোগে সমস্যা। সংযোগ দেখে আবার চেষ্টা করুন।',
    bigha: 'বিঘা', years: 'বছর', perBigha: 'প্রতি বিঘা', mm: 'মিমি', kg: 'কেজি',

    // home
    heroTitle: 'আপনার জমির জন্য সঠিক ফসল — নাসার স্যাটেলাইট তথ্য দিয়ে',
    heroText: 'জমির এলাকা, আগের ফসল আর আপনার লক্ষ্য জানান। ১ মিনিটে পাবেন সারা বছরের ফসল পরিকল্পনা, খরচ-লাভের হিসাব আর ঝুঁকির সতর্কতা — সম্পূর্ণ বিনামূল্যে।',
    heroCta: 'বিনামূল্যে পরামর্শ নিন',
    heroSecondary: 'মানচিত্রে দেখুন',
    feat1T: 'কোন ফসল লাগাবেন', feat1D: 'রবি, খরিফ-১ ও আমন — তিন মৌসুমের পরিকল্পনা।',
    feat2T: 'খরচ কমান, লাভ বাড়ান', feat2D: 'সেচের খরচ আর সম্ভাব্য লাভ টাকায় দেখুন।',
    feat3T: 'আগাম সতর্কতা', feat3D: 'বন্যা, খরা ও মাটির রসের ঝুঁকি আগেই জানুন।',
    feat4T: 'মুখে শুনুন', feat4D: 'পরামর্শটি বাংলায় শুনতে 🔊 চাপুন।',
    howTitle: 'কীভাবে কাজ করে', how1: 'জমি কোথায় তা বেছে নিন', how2: 'আগে কী চাষ করেছেন জানান', how3: 'আপনার লক্ষ্য বেছে নিন — পরামর্শ পান',
    helpTitle: 'সরাসরি কথা বলতে চান?', helpText: 'কৃষি কল সেন্টারে ফোন করুন — সরকারি, বিনামূল্যে',
    welcomeBack: 'স্বাগতম', myFarmsShort: 'আমার সংরক্ষিত জমি', loginBenefit: 'লগইন করলে আপনার জমি ও পরামর্শ সংরক্ষণ করে রাখতে পারবেন।',
    coverage: 'বর্তমানে রংপুর বিভাগের ৮ জেলা, ৫৮ উপজেলা ও ৫৩৬ ইউনিয়নে চালু।',

    // advisor
    advTitle: 'ফসলের পরামর্শ', step1: 'জমির এলাকা', step2: 'আগের ফসল', step3: 'লক্ষ্য',
    q1: 'আপনার জমি কোথায়?', useLocation: 'আমার অবস্থান ব্যবহার করুন', useLocationHint: 'ফোনের GPS দিয়ে নিকটতম ইউনিয়ন খুঁজে নেব',
    orChoose: 'অথবা তালিকা থেকে বেছে নিন', district: 'জেলা', upazila: 'উপজেলা', union: 'ইউনিয়ন',
    chooseDistrict: 'জেলা বেছে নিন', chooseUpazila: 'উপজেলা বেছে নিন', chooseUnion: 'ইউনিয়ন বেছে নিন (ঐচ্ছিক)',
    allUpazila: 'পুরো জেলা', allUnion: 'পুরো উপজেলা',
    locating: 'অবস্থান খোঁজা হচ্ছে…', locFound: 'পাওয়া গেছে', locDenied: 'অবস্থান পাওয়া যায়নি। তালিকা থেকে বেছে নিন।',
    q2: 'গত বছর রবি/প্রধান মৌসুমে কী চাষ করেছিলেন?', q2years: 'কত বছর ধরে টানা একই ফসল চাষ করছেন?', q2land: 'জমির পরিমাণ কত?',
    landHint: '১ বিঘা = ৩৩ শতাংশ (রংপুর অঞ্চলের প্রচলিত মাপ)',
    q3: 'এ বছর আপনার প্রধান লক্ষ্য কী?',
    goal_water_saving: 'পানি ও সেচ খরচ বাঁচানো', goal_water_saving_d: 'কম সেচে চাষ, ভূগর্ভের পানি রক্ষা',
    goal_soil_health: 'মাটি ভালো রাখা', goal_soil_health_d: 'মাটির উর্বরতা ও জৈব পদার্থ বাড়ানো',
    goal_max_profit: 'বেশি লাভ', goal_max_profit_d: 'বাজারে ভালো দামের ফসল',
    getAdvice: 'পরামর্শ দেখুন', needDistrict: 'অনুগ্রহ করে জেলা বেছে নিন।',
    load1: 'আপনার এলাকার অবস্থান মিলানো হচ্ছে', load2: 'নাসার বৃষ্টি, তাপমাত্রা ও মাটির রসের তথ্য আনা হচ্ছে',
    load3: '৬টি বিশেষজ্ঞ এজেন্ট ঝুঁকি যাচাই করছে', load4: 'আপনার জন্য সেরা ফসল চক্র তৈরি হচ্ছে',

    // results
    resTitle: 'আপনার জমির পরামর্শ', listen: 'শুনুন', stop: 'থামুন', print: 'প্রিন্ট', newAdvice: 'নতুন পরামর্শ',
    saveToFarms: 'আমার জমিতে সংরক্ষণ করুন', saved: 'সংরক্ষিত হয়েছে', loginToSave: 'লগইন করে সংরক্ষণ করুন',
    sow: 'বপন/রোপণ', harvest: 'ফসল তোলা', duration: 'সময়কাল', days: 'দিন', water: 'পানি লাগে', profitPerBigha: 'লাভ/বিঘা',
    yearPlan: 'সারা বছরের ফসল পরিকল্পনা', yourMoney: 'আপনার লাভ-ক্ষতি', yourMoneyNote: 'আপনার {land} বিঘা জমিতে, আগের পদ্ধতির ({base}) তুলনায় — বছরে',
    irrSaved: 'সেচ খরচ সাশ্রয়', irrMore: 'সেচ খরচ বাড়বে', profitUp: 'বছরে লাভ বাড়বে', profitDown: 'বছরে লাভ কমবে',
    waterLess: 'রবি মৌসুমে পানি কম লাগবে', nitrogen: 'বিনা খরচে সার', nitrogenUnit: 'ইউরিয়া সারের সমান নাইট্রোজেন পাবে প্রতি বিঘায় (বিনা খরচে, সর্বোচ্চ)',
    nowTodo: 'এখন কী করবেন', areaRisks: 'আপনার এলাকার ঝুঁকি', otherOptions: 'অন্য ভালো বিকল্প (রবি মৌসুম)',
    compareAll: 'সব ফসলের তুলনা', crop: 'ফসল', success: 'সফলতার সম্ভাবনা', ruleBased: 'অনুমান',
    expert: 'বিস্তারিত তথ্য (কৃষি কর্মকর্তা ও বিশেষজ্ঞদের জন্য)', climateChart: 'আপনার এলাকার মাসিক বৃষ্টি ও তাপমাত্রা (নাসা POWER, ২০০১–২০২৫ গড়)',
    rain: 'বৃষ্টি (মিমি)', temp: 'তাপমাত্রা (°C)', dataSource: 'তথ্যের উৎস', confidence: 'নির্ভরযোগ্যতা',
    conf_high: 'উচ্চ', conf_medium: 'মাঝারি', conf_low: 'কম', aiAgents: 'এআই এজেন্টের বিশ্লেষণ', model: 'মডেল', prediction: 'ফলাফল',
    scoreWeights: 'আপনার লক্ষ্য অনুযায়ী গুরুত্ব', satImage: 'আপনার এলাকার স্যাটেলাইট ছবি (Landsat, নাসা)',
    noResult: 'এখনো কোনো পরামর্শ নেওয়া হয়নি।', level_low: 'কম', level_moderate: 'মাঝারি', level_high: 'বেশি',
    yourLocation: 'আপনার এলাকা', goal: 'লক্ষ্য', instead: 'আগের ফসল',
    noBanglaVoice: 'এই ফোনে বাংলা কণ্ঠ পাওয়া যায়নি — ইংরেজিতে পড়ে শোনানো হচ্ছে না। লেখা পড়ে নিন অথবা Google TTS-এ বাংলা ভয়েস চালু করুন।',
    speechUnsupported: 'এই ব্রাউজারে শুনে নেওয়ার সুবিধা নেই।',

    // map
    mapTitle: 'নাসার স্যাটেলাইট মানচিত্র', mapIntro: 'স্তর বেছে নিন — সবুজ মানে সতেজ ফসল, নীল মানে ভেজা মাটি বা বৃষ্টি। ইউনিয়নের বিন্দুতে চাপ দিয়ে পরামর্শ নিন।',
    layer_none: 'সাধারণ মানচিত্র', layer_truecolor: 'আসল রঙের ছবি', layer_ndvi: 'ফসলের সবুজতা', layer_smap: 'মাটির রস', layer_rain: 'বৃষ্টি', layer_lst: 'মাটির তাপ',
    legend_ndvi: 'কম সবুজ → ঘন সবুজ ফসল', legend_smap: 'শুকনো → ভেজা মাটি', legend_rain: 'হালকা → ভারী বৃষ্টি', legend_lst: 'ঠান্ডা → গরম মাটি',
    legend_truecolor: 'মেঘমুক্ত দিনে উপগ্রহ থেকে তোলা ছবি', legend_none: 'রাস্তা ও এলাকার নাম দেখুন',
    layerDate: 'ছবির তারিখ', layerUnavailable: 'এই স্তরের ছবি এখন পাওয়া যাচ্ছে না (মেঘ বা নাসা সার্ভার)। অন্য স্তর দেখুন।',
    adviceHere: 'এই ইউনিয়নের পরামর্শ নিন', landType: 'জমির ধরন', mapLoadFail: 'মানচিত্র লোড হয়নি। ইন্টারনেট সংযোগ দেখুন।',

    // calculator
    calcTitle: 'সেচ ও খরচের হিসাব', calcIntro: 'কোন ফসলে কত পানি আর কত টাকার ডিজেল/বিদ্যুৎ লাগবে, আগেই হিসাব করুন।',
    pumpType: 'পাম্পের ধরন', diesel: 'ডিজেল', electric: 'বিদ্যুৎ', pumpHp: 'পাম্পের শক্তি (অশ্বশক্তি)', fuelPrice: 'ডিজেলের দাম (৳/লিটার)', powerPrice: 'বিদ্যুতের দাম (৳/ইউনিট)',
    waterNeeded: 'মোট পানি লাগবে', pumpHours: 'পাম্প চালাতে হবে', fuelNeeded: 'জ্বালানি লাগবে', totalCost: 'মোট সেচ খরচ', hours: 'ঘণ্টা', liter: 'লিটার', unit: 'ইউনিট',
    vsBoro: 'বোরো ধানের তুলনায় সাশ্রয়', calcNote: 'হিসাবটি গড় মানের উপর ভিত্তি করে — মাটি, আবহাওয়া ও পাম্পের অবস্থাভেদে কম-বেশি হবে।',
    converter: 'জমির মাপ রূপান্তর', decimal: 'শতাংশ', acre: 'একর', hectare: 'হেক্টর',

    // auth
    loginTitle: 'লগইন করুন', signupTitle: 'নতুন অ্যাকাউন্ট খুলুন', name: 'আপনার নাম', phone: 'মোবাইল নম্বর', password: 'পাসওয়ার্ড',
    phoneHint: 'যেমন: 01712345678', passwordHint: 'কমপক্ষে ৬ অক্ষর বা সংখ্যা', show: 'দেখুন', hide: 'লুকান',
    myDistrict: 'আপনার জেলা (ঐচ্ছিক)', noAccount: 'অ্যাকাউন্ট নেই?', haveAccount: 'আগে থেকেই অ্যাকাউন্ট আছে?',
    loginOk: 'লগইন সফল হয়েছে', signupOk: 'অ্যাকাউন্ট খোলা হয়েছে — স্বাগতম!', loggedOut: 'লগআউট হয়েছে',
    privacyNote: 'আপনার নম্বর শুধু লগইনের জন্য — কাউকে দেওয়া হবে না।',
    changePassword: 'পাসওয়ার্ড বদলান', currentPassword: 'বর্তমান পাসওয়ার্ড', newPassword: 'নতুন পাসওয়ার্ড', passwordChanged: 'পাসওয়ার্ড বদলানো হয়েছে',
    deleteAccount: 'অ্যাকাউন্ট মুছে ফেলুন', deleteAccountConfirm: 'আপনার অ্যাকাউন্ট, সব জমি ও পরামর্শ চিরতরে মুছে যাবে। নিশ্চিত?', accountDeleted: 'অ্যাকাউন্ট মুছে ফেলা হয়েছে',
    profileSaved: 'তথ্য সংরক্ষিত হয়েছে', memberSince: 'সদস্য হয়েছেন',

    // farms
    farmsTitle: 'আমার জমি', addFarm: 'নতুন জমি যোগ করুন', farmName: 'জমির নাম', farmNameHint: 'যেমন: বাড়ির পাশের জমি',
    noFarms: 'এখনো কোনো জমি যোগ করেননি।', getAdviceForFarm: 'পরামর্শ দেখুন', history: 'আগের পরামর্শ', noHistory: 'এখনো কোনো পরামর্শ সংরক্ষিত নেই।',
    farmSaved: 'জমি সংরক্ষিত হয়েছে', farmDeleted: 'জমি মুছে ফেলা হয়েছে', confirmDelete: 'নিশ্চিতভাবে মুছে ফেলবেন?', pastCrop: 'আগের ফসল',
    needLogin: 'এই পাতা দেখতে লগইন করুন',

    // about
    aboutTitle: 'নাসার তথ্য ও আমাদের পদ্ধতি',
  },
  en: {
    skip: 'Skip to content', brand: 'Krishi Bondhu AI', tagline: 'Crop advice from NASA data',
    footerHelp: 'Krishi Call Centre',
    footerNote: 'Built with NASA POWER, GPM, SMAP and MODIS climate data. Advice is for planning — confirm with your Upazila Agriculture Officer before final decisions.',
    nav_home: 'Home', nav_advisor: 'Advice', nav_map: 'Map', nav_calc: 'Irrigation', nav_farms: 'My farms', nav_about: 'NASA data',
    login: 'Sign in', signup: 'Create account', logout: 'Sign out', account: 'My account',
    back: 'Back', next: 'Next', cancel: 'Cancel', save: 'Save', delete: 'Delete', edit: 'Edit', close: 'Close',
    loading: 'Loading…', retry: 'Try again', networkError: 'Network problem. Check your connection and try again.',
    bigha: 'bigha', years: 'years', perBigha: 'per bigha', mm: 'mm', kg: 'kg',
    heroTitle: 'The right crop for your land — powered by NASA satellites',
    heroText: 'Tell us where your land is, what you grew and your goal. In one minute get a full-year crop plan, cost & profit estimate and risk warnings — free.',
    heroCta: 'Get free advice', heroSecondary: 'Open the map',
    feat1T: 'What to plant', feat1D: 'A plan for Rabi, Kharif-1 and Aman seasons.',
    feat2T: 'Cut costs, earn more', feat2D: 'See irrigation cost and expected profit in taka.',
    feat3T: 'Early warnings', feat3D: 'Know flood, drought and soil-moisture risk in advance.',
    feat4T: 'Listen', feat4D: 'Tap 🔊 to hear the advice read aloud.',
    howTitle: 'How it works', how1: 'Pick where your land is', how2: 'Tell us what you grew', how3: 'Choose your goal — get advice',
    helpTitle: 'Want to talk to someone?', helpText: 'Call the government Krishi Call Centre — free',
    welcomeBack: 'Welcome', myFarmsShort: 'My saved farms', loginBenefit: 'Sign in to save your farms and advice.',
    coverage: 'Currently live for 8 districts, 58 upazilas and 536 unions of Rangpur Division.',
    advTitle: 'Crop advice', step1: 'Location', step2: 'Last crop', step3: 'Goal',
    q1: 'Where is your land?', useLocation: 'Use my location', useLocationHint: 'We will find the nearest union with your phone GPS',
    orChoose: 'or choose from the list', district: 'District', upazila: 'Upazila', union: 'Union',
    chooseDistrict: 'Choose district', chooseUpazila: 'Choose upazila', chooseUnion: 'Choose union (optional)',
    allUpazila: 'Whole district', allUnion: 'Whole upazila',
    locating: 'Finding your location…', locFound: 'Found', locDenied: 'Could not get your location. Please choose from the list.',
    q2: 'What did you grow last year in the main (Rabi) season?', q2years: 'For how many years in a row have you grown it?', q2land: 'How much land?',
    landHint: '1 bigha = 33 decimal (common in Rangpur)',
    q3: 'What is your main goal this year?',
    goal_water_saving: 'Save water & irrigation cost', goal_water_saving_d: 'Less pumping, protect groundwater',
    goal_soil_health: 'Keep soil healthy', goal_soil_health_d: 'Restore fertility and organic matter',
    goal_max_profit: 'More profit', goal_max_profit_d: 'Crops with a good market price',
    getAdvice: 'Show advice', needDistrict: 'Please choose a district.',
    load1: 'Matching your location', load2: 'Fetching NASA rain, temperature and soil moisture',
    load3: '6 specialist agents are checking risks', load4: 'Building the best rotation for you',
    resTitle: 'Advice for your land', listen: 'Listen', stop: 'Stop', print: 'Print', newAdvice: 'New advice',
    saveToFarms: 'Save to my farms', saved: 'Saved', loginToSave: 'Sign in to save',
    sow: 'Sow / transplant', harvest: 'Harvest', duration: 'Duration', days: 'days', water: 'Water need', profitPerBigha: 'Profit/bigha',
    yearPlan: 'Your crop plan for the year', yourMoney: 'Your money', yourMoneyNote: 'On your {land} bigha, compared with your current pattern ({base}) — per year',
    irrSaved: 'Irrigation cost saved', irrMore: 'Extra irrigation cost', profitUp: 'More profit per year', profitDown: 'Less profit per year',
    waterLess: 'Less water in Rabi', nitrogen: 'Free fertiliser', nitrogenUnit: 'urea-equivalent nitrogen per bigha, free from legumes (up to)',
    nowTodo: 'What to do now', areaRisks: 'Risks in your area', otherOptions: 'Other good options (Rabi)',
    compareAll: 'Compare all crops', crop: 'Crop', success: 'Chance of success', ruleBased: 'estimate',
    expert: 'Details (for agriculture officers & experts)', climateChart: 'Monthly rain and temperature in your area (NASA POWER, 2001–2025 mean)',
    rain: 'Rain (mm)', temp: 'Temperature (°C)', dataSource: 'Data source', confidence: 'Confidence',
    conf_high: 'High', conf_medium: 'Medium', conf_low: 'Low', aiAgents: 'AI agent analysis', model: 'Model', prediction: 'Result',
    scoreWeights: 'Weights for your goal', satImage: 'Satellite image of your area (Landsat, NASA)',
    noResult: 'No advice yet.', level_low: 'Low', level_moderate: 'Moderate', level_high: 'High',
    yourLocation: 'Your area', goal: 'Goal', instead: 'Previous crop',
    noBanglaVoice: 'No Bangla voice is installed on this device. Install a Bangla voice (Google TTS) to listen.',
    speechUnsupported: 'Listening is not supported in this browser.',
    mapTitle: 'NASA satellite map', mapIntro: 'Pick a layer — green means healthy crops, blue means wet soil or rain. Tap a union dot to get advice.',
    layer_none: 'Street map', layer_truecolor: 'True colour', layer_ndvi: 'Crop greenness', layer_smap: 'Soil moisture', layer_rain: 'Rain', layer_lst: 'Land heat',
    legend_ndvi: 'Sparse → dense green crops', legend_smap: 'Dry → wet soil', legend_rain: 'Light → heavy rain', legend_lst: 'Cool → hot ground',
    legend_truecolor: 'Satellite photo on a clear day', legend_none: 'Roads and place names',
    layerDate: 'Image date', layerUnavailable: 'This layer is not available right now (clouds or NASA server). Try another layer.',
    adviceHere: 'Get advice for this union', landType: 'Land type', mapLoadFail: 'Map failed to load. Check your connection.',
    calcTitle: 'Irrigation & cost calculator', calcIntro: 'Work out how much water and diesel/electricity each crop needs before you plant.',
    pumpType: 'Pump type', diesel: 'Diesel', electric: 'Electric', pumpHp: 'Pump power (HP)', fuelPrice: 'Diesel price (৳/litre)', powerPrice: 'Electricity price (৳/unit)',
    waterNeeded: 'Total water needed', pumpHours: 'Pump running time', fuelNeeded: 'Fuel needed', totalCost: 'Total irrigation cost', hours: 'hours', liter: 'litres', unit: 'units',
    vsBoro: 'Saved compared with Boro rice', calcNote: 'Estimates use average values — real needs vary with soil, weather and pump condition.',
    converter: 'Land unit converter', decimal: 'decimal', acre: 'acre', hectare: 'hectare',
    loginTitle: 'Sign in', signupTitle: 'Create a new account', name: 'Your name', phone: 'Mobile number', password: 'Password',
    phoneHint: 'e.g. 01712345678', passwordHint: 'At least 6 letters or digits', show: 'Show', hide: 'Hide',
    myDistrict: 'Your district (optional)', noAccount: 'No account yet?', haveAccount: 'Already have an account?',
    loginOk: 'Signed in', signupOk: 'Account created — welcome!', loggedOut: 'Signed out',
    privacyNote: 'Your number is only used to sign in — never shared.',
    changePassword: 'Change password', currentPassword: 'Current password', newPassword: 'New password', passwordChanged: 'Password changed',
    deleteAccount: 'Delete account', deleteAccountConfirm: 'Your account, farms and saved advice will be deleted forever. Are you sure?', accountDeleted: 'Account deleted',
    profileSaved: 'Saved', memberSince: 'Member since',
    farmsTitle: 'My farms', addFarm: 'Add a farm', farmName: 'Farm name', farmNameHint: 'e.g. Field next to the house',
    noFarms: 'You have not added any farms yet.', getAdviceForFarm: 'Get advice', history: 'Past advice', noHistory: 'No saved advice yet.',
    farmSaved: 'Farm saved', farmDeleted: 'Farm deleted', confirmDelete: 'Delete this for sure?', pastCrop: 'Previous crop',
    needLogin: 'Sign in to see this page',
    aboutTitle: 'NASA data & how it works',
  },
};

let lang = storage.get('kb_lang') || 'bn';

export function getLang() { return lang; }
export function setLang(next) {
  lang = next === 'en' ? 'en' : 'bn';
  storage.set('kb_lang', lang);
  document.documentElement.lang = lang;
}
export function t(key, vars) {
  let s = (STRINGS[lang] && STRINGS[lang][key]) ?? STRINGS.bn[key] ?? key;
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, v);
  return s;
}
/** Pick the bn/en variant of an API field: pick(obj, 'title') → obj.title_bn or obj.title_en */
export function pick(obj, base = '') {
  if (!obj) return '';
  if (!base) return obj[lang] ?? obj.bn ?? '';
  return obj[`${base}_${lang}`] ?? obj[`${base}_bn`] ?? obj[base] ?? '';
}
export function num(value, opts = {}) {
  if (value === null || value === undefined || Number.isNaN(value)) return '–';
  return new Intl.NumberFormat(lang === 'bn' ? 'bn-BD' : 'en-IN', { maximumFractionDigits: 1, ...opts }).format(value);
}
export function taka(value) {
  return `৳${num(Math.round(value), { maximumFractionDigits: 0 })}`;
}
export function applyStaticTranslations(root = document) {
  root.querySelectorAll('[data-i18n]').forEach((el) => { el.textContent = t(el.dataset.i18n); });
}
setLang(lang);
