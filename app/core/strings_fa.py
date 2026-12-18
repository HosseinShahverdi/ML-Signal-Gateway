# Persian (fa) strings. Keys are the English source text.
# Symbols, prices and code stay left-to-right (see i18n.ltr). Product and strategy names stay in English.
FA: dict[str, str] = {
    # navigation
    "Workspace": "فضای کار", "Data": "داده‌ها", "Train": "آموزش", "Models": "مدل‌ها", "Strategies": "استراتژی‌ها",
    "Signals": "سیگنال‌ها", "Publish": "انتشار", "Users": "کاربران", "Roles": "نقش‌ها", "Access codes": "کدهای دسترسی",
    "Plans": "پلن‌ها", "Payments": "پرداخت‌ها", "Exchanges": "صرافی‌ها", "App control": "کنترل اپ", "Legal": "قوانین",
    "Trades": "معاملات", "Risk": "ریسک", "Settings": "تنظیمات", "Auto-trade": "ترید خودکار", "My account": "حساب من",
    "New strategy": "استراتژی جدید", "KILL SWITCH": "توقف اضطراری", "RESUME": "ادامه", "MODE: {m}": "حالت: {m}",
    "PAPER": "آزمایشی", "DEMO": "دمو", "LIVE": "واقعی", "HALTED": "متوقف",
    "PAPER > DEMO > LIVE. Resume from HALTED always returns to PAPER.":
        "آزمایشی > دمو > واقعی. ادامه پس از توقف همیشه به حالت آزمایشی برمی‌گردد.",
    "Switch to LIVE": "رفتن به حالت واقعی", "Real account orders. Type LIVE to confirm:":
        "سفارش روی حساب واقعی. برای تأیید LIVE را تایپ کنید:",
    "Switch to DEMO": "رفتن به حالت دمو", "Place orders on the demo account?": "سفارش‌ها روی حساب دمو ثبت شود؟",
    "Kill switch ON: new orders halted on admin MT5 and PC clients.":
        "توقف اضطراری فعال شد: سفارش جدید روی MT5 ادمین و کلاینت‌های PC متوقف شد.",
    "Webhook": "وبهوک", "MT5": "MT5", "Telegram": "تلگرام", "Model pairs_xgb_v3": "مدل pairs_xgb_v3",
    "Connected": "متصل", "Theme": "پوسته", "Notifications": "اعلان‌ها", "Admin": "ادمین",
    "MT5 connected": "MT5 متصل", "Hub connected": "هاب متصل", "Plan: Pro until 2027-01-10": "پلن: حرفه‌ای تا 2027-01-10",
    "Restricted client: you can use the panels your admin allowed. Your MT5 login stays on this PC.":
        "کلاینت محدود: فقط پنل‌هایی که ادمین اجازه داده در دسترس است. ورود MT5 شما روی همین رایانه می‌ماند.",
    "Locked by admin": "قفل‌شده توسط ادمین",

    # common words
    "All": "همه", "Forex": "فارکس", "Crypto": "کریپتو", "FX": "فارکس", "Arbitrage": "آربیتراژ",
    "BUY": "خرید", "SELL": "فروش", "ARB": "آربیتراژ", "Scalping": "اسکالپ", "Short-term": "کوتاه‌مدت",
    "Swing": "سوینگ", "Long-term": "بلندمدت", "In trade": "در معامله", "Waiting": "در انتظار", "TP hit": "حد سود",
    "SL hit": "حد ضرر", "Expired": "منقضی", "Cancelled": "لغو شده", "Today": "امروز", "today": "امروز",
    "Yesterday": "دیروز", "now": "اکنون", "Now": "اکنون", "Entry": "ورود", "yes": "بله", "No": "خیر", "ON": "روشن",
    "off": "خاموش", "On": "روشن", "optional": "اختیاری", "pending": "در انتظار", "live": "زنده", "sent": "ارسال شد",
    "English": "انگلیسی", "Persian": "فارسی", "System": "سیستم", "Light": "روشن", "Dark": "تیره",
    "Gregorian": "میلادی", "Jalali": "شمسی", "Compact": "فشرده", "Normal": "معمولی", "Auto": "خودکار",
    "LTR": "چپ‌به‌راست", "RTL": "راست‌به‌چپ", "Copy": "کپی", "Save": "ذخیره", "Test": "تست", "Revoke": "ابطال",
    "Pin": "سنجاق", "Unpin": "برداشتن سنجاق", "Follow": "دنبال کردن", "Demo": "دمو", "Member": "عضو",
    "PC trader": "تریدر PC", "Mbr": "عضو", "PC": "PC", "Custom": "سفارشی", "Members": "اعضا", "Role": "نقش",
    "Plan": "پلن", "Status": "وضعیت", "Time": "زمان", "Symbol": "نماد", "Side": "جهت", "Type": "نوع",
    "Score": "امتیاز", "Execution": "اجرا", "Note": "یادداشت", "Name": "نام", "Username": "نام کاربری",
    "Seen": "آخرین بازدید", "Market": "بازار", "Source": "منبع", "Model": "مدل", "Module": "ماژول",
    "Strategy": "استراتژی", "Style": "سبک", "Expiry": "انقضا", "Min score": "حداقل امتیاز", "Visible": "نمایش",
    "Label": "برچسب", "Uses": "دفعات استفاده", "Expires": "انقضا", "Code": "کد", "Amount": "مبلغ",
    "Network": "شبکه", "Ref": "شماره", "Exchange": "صرافی", "Markets": "بازارها", "API docs": "مستندات API",
    "Adapter": "آداپتور", "Result": "نتیجه", "Lot": "لات", "Venue": "محل اجرا", "Fill": "پرشدن", "Signal": "سیگنال",
    "App": "اپ", "Title": "عنوان", "Message": "پیام", "Audience": "مخاطبان", "Version": "نسخه",
    "Language": "زبان", "Digits": "ارقام", "Calendar": "تقویم", "Density": "تراکم", "Layout direction": "جهت چیدمان",
    "Mode": "حالت", "Kill switch": "توقف اضطراری", "Feature": "ویژگی", "Features": "ویژگی‌ها",
    "Rows": "ردیف‌ها", "Trained": "آموزش", "Libraries": "کتابخانه‌ها", "Lift": "بهبود", "AUC": "AUC", "F1": "F1",
    "Precision": "دقت", "Recall": "بازیابی", "Required": "الزامی", "Sold": "فروخته‌شده", "Included": "شامل",
    "Ends": "پایان", "Joined": "عضویت", "Devices": "دستگاه‌ها", "Broker": "بروکر", "Server": "سرور",
    "Account type": "نوع حساب", "Account": "حساب", "Client version": "نسخه کلاینت", "PC devices": "دستگاه‌های PC",
    "Read": "خواندن", "Spot": "اسپات", "Spot, Futures": "اسپات، فیوچرز", "Data range": "بازه داده",
    "Score output": "خروجی امتیاز", "AUC / F1": "AUC / F1", "Win rate, score 60+": "نرخ برد، امتیاز +60",
    "Confirmations": "تأییدها", "Pay-to address": "آدرس پرداخت", "Tx hash": "هش تراکنش", "Role / plan": "نقش / پلن",
    "Selected": "انتخاب‌شده", "News": "اخبار", "Notice": "اطلاعیه", "Alert": "هشدار",
    "Manual": "دستی", "Auto-approve": "تأیید خودکار", "None": "هیچ", "Basic": "پایه", "Pro": "حرفه‌ای",
    "Elite": "نخبه", "Limit": "لیمیت", "Stop": "استاپ", "Market order": "مارکت",
    "Active": "فعال", "Pending": "در انتظار", "Suspended": "تعلیق", "Banned": "مسدود", "PC users": "کاربران PC",
    "Equity": "سرمایه", "Score bands": "باندهای امتیاز", "Log": "گزارش", "All signals": "همه سیگنال‌ها",
    "Score 60+ only": "فقط امتیاز +60", "-": "-",

    # badges
    "ACTIVE": "فعال", "PAID": "پرداخت شد", "PUBLISHED": "منتشر شده", "Ready": "آماده", "AVAILABLE": "موجود",
    "NEW": "جدید", "CONFIRMING": "در حال تأیید", "SHADOW": "سایه", "In dev": "در حال توسعه", "PENDING": "در انتظار",
    "AWAITING": "منتظر پرداخت", "DRAFT": "پیش‌نویس", "REVIEW": "بررسی", "UNDERPAID": "کم‌پرداخت",
    "SUSPENDED": "تعلیق", "NOTICE": "اطلاعیه", "BANNED": "مسدود", "REVOKED": "باطل", "ALERT": "هشدار",
    "SOLD OUT": "تمام شد", "EXPIRED": "منقضی", "USED": "استفاده‌شده", "ARCHIVED": "بایگانی", "HIDDEN": "پنهان",
    "CANCELLED": "لغو شده", "NEWS": "خبر", "RUNNING": "در حال اجرا",

    # score bands
    "STRONG": "قوی", "GOOD": "خوب", "CAUTION": "احتیاط", "RISKY": "پرریسک", "VERY RISKY": "بسیار پرریسک",
    "Low risk": "ریسک کم", "Moderate-low risk": "ریسک متوسط به پایین", "Medium risk": "ریسک متوسط",
    "High risk": "ریسک بالا", "Very high risk": "ریسک بسیار بالا",

    # workspace
    "Modules": "ماژول‌ها", "XGBoost": "XGBoost", "Random Forest": "جنگل تصادفی", "LightGBM": "LightGBM",
    "Isolation Forest": "جنگل ایزوله", "K-Means regime": "رژیم K-Means", "Logistic Reg.": "رگرسیون لجستیک",
    "Ensemble": "ترکیبی", "Rand. Forest": "جنگل تصادفی", "Isolation F.": "جنگل ایزوله", "K-Means": "K-Means",
    "Select module": "انتخاب ماژول", "Train data": "داده‌های آموزش", "{n} files": "{n} فایل",
    "{n} rows - labeled": "{n} ردیف - برچسب‌دار", "Upload file": "بارگذاری فایل", "Delete file": "حذف فایل",
    "TRAIN SELECTED MODULE": "آموزش ماژول انتخاب‌شده", "live - all published": "زنده - همه منتشر شده",
    "Win rate, score 80+": "نرخ برد، امتیاز +80", "Win rate, score 1-39": "نرخ برد، امتیاز 1 تا 39",
    "Signals today": "سیگنال‌های امروز", "Average score": "میانگین امتیاز", "vs 48% all": "در برابر ٪48 کل",
    "risky band": "باند پرریسک", "all published": "همه منتشر شده", "Win rate by score band": "نرخ برد بر اساس باند امتیاز",
    "Live log": "گزارش زنده",

    # data / train
    "1 Data": "۱ داده", "2 Map columns": "۲ نگاشت ستون‌ها", "3 Module": "۳ ماژول", "4 Train": "۴ آموزش",
    "5 Evaluate": "۵ ارزیابی", "Generate sample dataset": "ساخت داده نمونه",
    "Excel or CSV with features and a TRUE/FALSE result column. Splits are time-ordered; leakage is flagged.":
        "اکسل یا CSV با ویژگی‌ها و ستون نتیجه TRUE/FALSE. تقسیم داده به ترتیب زمان است و نشت اطلاعات علامت‌گذاری می‌شود.",
    "Dataset preview": "پیش‌نمایش داده", "Continue to Train": "ادامه به آموزش",
    "Could not read file: {e}": "خواندن فایل ممکن نشد: {e}",
    "{rows} rows - {rate}% TRUE - {miss} missing - sorted by time":
        "{rows} ردیف - ٪{rate} TRUE - {miss} مقدار خالی - مرتب بر اساس زمان",
    "Module and parameters": "ماژول و پارامترها", "Split (time-ordered)": "تقسیم (ترتیب زمانی)",
    "Train 70% Val 15% Test 15%": "آموزش ٪70 اعتبارسنجی ٪15 آزمون ٪15", "Calibrate score 1-100": "کالیبره کردن امتیاز 1 تا 100",
    "Class weights": "وزن کلاس‌ها", "Back to data": "بازگشت به داده", "Results": "نتایج",
    "Dataset: {n}": "داده: {n}", "No dataset loaded: a sample dataset will be generated.":
        "داده‌ای بارگذاری نشده: یک داده نمونه ساخته می‌شود.",
    "Training {p}%": "در حال آموزش ٪{p}", "Confusion matrix (test)": "ماتریس درهم‌ریختگی (آزمون)",
    "pred F": "پیش‌بینی F", "pred T": "پیش‌بینی T", "Feature importance": "اهمیت ویژگی‌ها",
    "Win rate by score band (test period)": "نرخ برد بر اساس باند امتیاز (دوره آزمون)",
    "Calibrated: a score of 70 is about a 70% historical win rate.":
        "کالیبره: امتیاز 70 یعنی حدود ٪70 نرخ برد تاریخی.",
    "Calibration (reliability)": "کالیبراسیون (اعتمادپذیری)", "Bands separate win rates: OK": "باندها نرخ برد را جدا می‌کنند: درست",
    "Bands do not separate win rates yet": "باندها هنوز نرخ برد را جدا نمی‌کنند",
    "Reliability error {e}%": "خطای اعتمادپذیری ٪{e}", "Save model": "ذخیره مدل", "Export bundle": "خروجی بسته",
    "Train a model first.": "ابتدا یک مدل آموزش دهید.", "Saved {p}": "ذخیره شد: {p}",

    # models
    "Model registry": "رجیستری مدل‌ها", "Search models": "جستجوی مدل‌ها", "Compare selected": "مقایسه انتخاب‌شده‌ها",
    "Prediction API (local)": "API پیش‌بینی (محلی)", "Copy example": "کپی نمونه", "API settings": "تنظیمات API",
    "Model details": "جزئیات مدل", "1-100, calibrated": "1 تا 100، کالیبره", "Set as ACTIVE": "فعال کردن",
    "Export bundle (.zip)": "خروجی بسته (.zip)", "Export ONNX": "خروجی ONNX", "Shadow mode": "حالت سایه",
    "Delete model": "حذف مدل",

    # strategies / wizard
    "Strategy catalog": "فهرست استراتژی‌ها",
    "New strategies appear in the mobile app and PC clients automatically after you activate them.":
        "استراتژی‌های جدید پس از فعال‌سازی خودکار در اپ موبایل و کلاینت‌های PC نمایش داده می‌شوند.",
    "New strategies appear in the mobile app and PC clients automatically after you activate them. No app update needed.":
        "استراتژی‌های جدید پس از فعال‌سازی خودکار در اپ موبایل و کلاینت‌های PC نمایش داده می‌شوند. نیازی به بروزرسانی اپ نیست.",
    "TradingView webhook": "وبهوک TradingView", "Python plugin": "افزونه پایتون", "Python plugin (.py)": "افزونه پایتون (.py)",
    "No-code rules": "قوانین بدون کد", "Import definition": "وارد کردن تعریف", "{p}% / {m} min": "٪{p} / {m} دقیقه",
    "Basics": "مشخصات", "Signal source": "منبع سیگنال", "Signal mapping": "نگاشت سیگنال", "Features and data": "ویژگی‌ها و داده",
    "Access and plans": "دسترسی و پلن‌ها", "Review and activate": "بررسی و فعال‌سازی", "Save draft": "ذخیره پیش‌نویس",
    "Activate": "فعال‌سازی", "1 Basics": "۱ مشخصات", "2 Signal source": "۲ منبع سیگنال", "3 Signal mapping": "۳ نگاشت سیگنال",
    "Select style (required)": "انتخاب سبک (الزامی)", "Signal style": "سبک سیگنال",
    "Description (English)": "توضیح (انگلیسی)", "Description (Persian)": "توضیح (فارسی)",
    "Pine Script strategy sends alerts.\nMost common. No code upload.":
        "استراتژی Pine Script هشدار می‌فرستد.\nرایج‌ترین روش. بدون بارگذاری کد.",
    "Runs inside the program.\nAdmin-only upload, sandboxed.": "داخل برنامه اجرا می‌شود.\nفقط ادمین، در محیط ایزوله.",
    "Build conditions from indicators\nin the program.": "ساخت شرط با اندیکاتورها\nدر خود برنامه.",
    "Load a .json strategy file\nexported from another PC.": "بارگذاری فایل json استراتژی\nاز رایانه دیگر.",
    "Alert field": "فیلد هشدار", "Signal field": "فیلد سیگنال", "symbol": "نماد", "side (buy / sell)": "جهت (خرید / فروش)",
    "entry": "ورود", "stop loss": "حد ضرر", "take profit": "حد سود", "model features": "ویژگی‌های مدل", "legs": "لگ‌ها",
    "arbitrage": "آربیتراژ", "Expiry by price difference": "انقضا بر اساس اختلاف قیمت",
    "Max distance from entry": "حداکثر فاصله از ورود", "or in ATR multiples": "یا بر حسب ضریب ATR",
    "Safety max age": "حداکثر عمر ایمنی", "Arbitrage: min net edge": "آربیتراژ: حداقل سود خالص",
    "max signal life": "حداکثر عمر سیگنال", "Entry type": "نوع ورود",
    "Entry reached: price touches entry level -> status In trade": "رسیدن به ورود: قیمت به سطح ورود برسد ← وضعیت در معامله",
    "Alert message and checks": "پیام هشدار و بررسی‌ها", "Copy alert text": "کپی متن هشدار", "Test alert": "هشدار آزمایشی",
    "Checks": "بررسی‌ها", "Appears in the app as": "نمایش در اپ به صورت",
    "Arbitrage / Forex / Medium risk": "آربیتراژ / فارکس / ریسک متوسط",
    "Statistical arbitrage on a gold/forex pair. Both legs shown.": "آربیتراژ آماری روی یک جفت طلا/فارکس. هر دو لگ نمایش داده می‌شود.",
    "Alert text copied.": "متن هشدار کپی شد.", "Test alert failed: {e}": "هشدار آزمایشی ناموفق بود: {e}",
    "Test alert received. Mapping valid.": "هشدار آزمایشی دریافت شد. نگاشت معتبر است.",
    "Signal style set (required)": "سبک سیگنال تعیین شده (الزامی)", "Mapping valid": "نگاشت معتبر",
    "Test alert received": "هشدار آزمایشی دریافت شد", "Model attached": "مدل متصل شده",
    "Visible in app after activation": "پس از فعال‌سازی در اپ نمایش داده می‌شود", "Draft saved.": "پیش‌نویس ذخیره شد.",
    "A strategy cannot be activated until its style is set and a test alert has been received.":
        "تا وقتی سبک استراتژی تعیین نشده و هشدار آزمایشی دریافت نشده، فعال‌سازی ممکن نیست.",
    "Activated. The catalog was updated for apps and PC clients.": "فعال شد. فهرست برای اپ‌ها و کلاینت‌های PC بروز شد.",

    # signals
    "Min score: any": "حداقل امتیاز: همه", "Live signal feed": "فید زنده سیگنال‌ها",
    "every signal is published": "همه سیگنال‌ها منتشر می‌شوند", "Executed": "اجرا شد", "Sent only": "فقط ارسال",
    "Signal detail": "جزئیات سیگنال", "Very high risk: second tap needed to copy levels.":
        "ریسک بسیار بالا: برای کپی سطوح، دوباره بزنید.", "High risk: the model sees low odds.": "ریسک بالا: مدل احتمال کمی می‌بیند.",
    "Score breakdown": "جزئیات امتیاز", "Model score": "امتیاز مدل", "Spread flag (high)": "هشدار اسپرد (بالا)",
    "News window": "بازه اخبار", "Final score": "امتیاز نهایی", "Price and expiry": "قیمت و انقضا",
    "Valid while price stays within 0.15% of entry ({lo} - {hi}). Now {a}% away.":
        "تا وقتی معتبر است که قیمت در ٪0.15 ورود بماند ({lo} - {hi}). اکنون ٪{a} فاصله.",
    "Status timeline": "خط زمانی وضعیت", "Published, waiting for entry": "منتشر شد، در انتظار ورود",
    "Price reached entry": "قیمت به ورود رسید", "Take profit touched": "حد سود لمس شد", "Stop loss touched": "حد ضرر لمس شد",
    "Expired: price moved away": "منقضی: قیمت دور شد", "Invalidated by admin": "ابطال توسط ادمین",
    "Waiting for TP or SL": "در انتظار حد سود یا ضرر", "Waiting for entry": "در انتظار ورود", "Delivery": "تحویل",
    "Mobile app": "اپ موبایل", "{n} users": "{n} کاربر", "Admin MT5": "MT5 ادمین", "User auto-trade": "ترید خودکار کاربران",
    "executed": "اجرا شد", "sent only": "فقط ارسال", "6 users": "6 کاربر", "Pin to feed": "سنجاق در فید",
    "Invalidate": "ابطال",
    "Channels": "کانال‌ها", "41 online - 43 members": "41 آنلاین - 43 عضو", "Email / Discord": "ایمیل / دیسکورد",
    "planned for later": "برای بعد", "Message template": "قالب پیام", "Preview (compact)": "پیش‌نمایش (فشرده)",
    "Languages": "زبان‌ها", "Send test": "ارسال آزمایشی", "Save template": "ذخیره قالب",
    "Test sent to Telegram.": "پیام آزمایشی به تلگرام ارسال شد.",
    "The same compact text goes to Telegram and the app. The app also shows live status (waiting, in trade, TP, SL).":
        "همین متن فشرده به تلگرام و اپ می‌رود. اپ وضعیت زنده را هم نشان می‌دهد (انتظار، در معامله، حد سود، حد ضرر).",
    "Score bands and colors": "باندها و رنگ‌های امتیاز", "Edges and colors are fixed so users learn them once.":
        "مرزها و رنگ‌ها ثابت‌اند تا کاربران یک بار یاد بگیرند.", "Delivery log": "گزارش تحویل",
    "Telegram OK": "تلگرام OK", "App {n}": "اپ {n}",
    "Offline members receive the push later and see the signal in the feed.":
        "اعضای آفلاین بعداً اعلان را دریافت می‌کنند و سیگنال را در فید می‌بینند.",
    "Unknown placeholder in template": "جای‌نگهدار ناشناخته در قالب",
    "Trades and orders": "معاملات و سفارش‌ها", "admin MT5 (paper) and member executions": "MT5 ادمین (آزمایشی) و اجرای اعضا",
    "Members' exchanges": "صرافی‌های اعضا", "paper fill": "پرشدن آزمایشی", "filled": "پر شد",
    "No duplicate orders per signal and account; results verified; reconciled on restart.":
        "بدون سفارش تکراری برای هر سیگنال و حساب؛ نتایج بررسی و پس از راه‌اندازی مجدد تطبیق داده می‌شوند.",

    # users
    "Search users": "جستجوی کاربران", "User detail": "جزئیات کاربر", "{d} via code {c}": "{d} با کد {c}",
    "ON, min score 60": "روشن، حداقل امتیاز 60", "Restrictions": "محدودیت‌ها", "Can connect exchange": "اتصال صرافی مجاز",
    "Can use auto-trade": "ترید خودکار مجاز", "Can use PC client": "کلاینت PC مجاز",
    "Read-only (no copy levels)": "فقط خواندنی (بدون کپی سطوح)", "Hide arbitrage": "پنهان کردن آربیتراژ",
    "Strategies allowed": "استراتژی‌های مجاز", "Max devices": "حداکثر دستگاه", "Signal delay": "تأخیر سیگنال",
    "Auto-trade risk cap": "سقف ریسک ترید خودکار", "Access ends": "پایان دسترسی",
    "Restrictions combine with plan features; the stricter rule wins.": "محدودیت‌ها با امکانات پلن ترکیب می‌شوند؛ قانون سخت‌گیرانه‌تر اعمال می‌شود.",
    "Actions": "اقدامات", "Rename": "تغییر نام", "Reset password": "بازنشانی رمز", "Kick (sign out)": "اخراج (خروج)",
    "Suspend": "تعلیق", "Unsuspend": "رفع تعلیق", "Send message": "ارسال پیام", "View activity": "مشاهده فعالیت",
    "Revoke keys": "ابطال کلیدها", "BAN user": "مسدود کردن کاربر", "Unban": "رفع مسدودی",
    "Delete account and keys": "حذف حساب و کلیدها",
    "Every action is written to the audit log. Kick ends sessions; the member may sign in again. Ban blocks sign-in, pauses auto-trade, can revoke keys.":
        "هر اقدام در گزارش ممیزی ثبت می‌شود. اخراج نشست‌ها را می‌بندد و عضو می‌تواند دوباره وارد شود. مسدودی ورود را می‌بندد، ترید خودکار را متوقف و کلیدها را باطل می‌کند.",
    "Done. Logged to the audit log.": "انجام شد. در گزارش ممیزی ثبت شد.", "Display name": "نام نمایشی",
    "One-time login code for @{u} (valid 10 minutes):\n\n{c}\n\nOld sessions were ended. The member must set a new password.":
        "کد ورود یک‌بارمصرف برای @{u} (اعتبار 10 دقیقه):\n\n{c}\n\nنشست‌های قبلی بسته شد. عضو باید رمز جدید تعیین کند.",
    "Message (stored encrypted)": "پیام (رمزنگاری‌شده ذخیره می‌شود)", "Reason": "دلیل",
    "Delete @{u} and their stored exchange keys? This cannot be undone.": "@{u} و کلیدهای صرافی ذخیره‌شده‌اش حذف شود؟ قابل بازگشت نیست.",

    # roles
    "Roles and permissions": "نقش‌ها و مجوزها", "admin sets what each role can do": "ادمین تعیین می‌کند هر نقش چه کاری انجام دهد",
    "Permission": "مجوز", "SIGNALS": "سیگنال‌ها", "STRATEGIES": "استراتژی‌ها", "MODELS": "مدل‌ها",
    "AUTO-TRADE": "ترید خودکار", "USERS AND MONEY": "کاربران و مالی", "SYSTEM": "سیستم",
    "View signals": "مشاهده سیگنال‌ها", "Publish / invalidate / pin": "انتشار / ابطال / سنجاق",
    "View strategy list": "مشاهده فهرست استراتژی‌ها", "Create / edit strategies": "ساخت / ویرایش استراتژی",
    "Upload Python plugin": "بارگذاری افزونه پایتون", "Train / manage models": "آموزش / مدیریت مدل‌ها",
    "MT5 auto-trade (PC client)": "ترید خودکار MT5 (کلاینت PC)", "Exchange auto-trade (app)": "ترید خودکار صرافی (اپ)",
    "Manage users / ban": "مدیریت کاربران / مسدودی", "Plans and payments": "پلن‌ها و پرداخت‌ها",
    "View own subscription": "مشاهده اشتراک خود", "Risk limits and settings": "محدودیت‌های ریسک و تنظیمات",
    "Terms and news": "قوانین و اخبار",
    "Custom role cells are editable toggles. Per-user overrides sit in Users > Restrictions.":
        "خانه‌های نقش سفارشی قابل تغییرند. استثناهای هر کاربر در کاربران > محدودیت‌ها است.",
    "PC client access (restricted)": "دسترسی کلاینت PC (محدود)",
    "A PC trader runs the same program in client mode. They see only what you allow, and use their own MT5.":
        "تریدر PC همین برنامه را در حالت کلاینت اجرا می‌کند. فقط آنچه شما اجازه دهید را می‌بیند و از MT5 خودش استفاده می‌کند.",
    "Allowed panels": "پنل‌های مجاز", "Auto-trade (MT5), Signals (read), My account, Settings":
        "ترید خودکار (MT5)، سیگنال‌ها (خواندنی)، حساب من، تنظیمات",
    "Strategies, Models, Users...": "استراتژی‌ها، مدل‌ها، کاربران...", "Open PC client preview": "پیش‌نمایش کلاینت PC",
    "Create PC access": "ساخت دسترسی PC", "Extra panels allowed": "پنل‌های اضافه مجاز", "Strategies (view)": "استراتژی‌ها (مشاهده)",
    "Max PC devices": "حداکثر دستگاه PC", "Min app version": "حداقل نسخه اپ", "Create and show login code": "ساخت و نمایش کد ورود",
    "The PC trader signs in with username and password. Their MT5 login never leaves their PC. Admin can revoke the PC device any time.":
        "تریدر PC با نام کاربری و رمز وارد می‌شود. ورود MT5 او هرگز از رایانه‌اش خارج نمی‌شود. ادمین هر زمان می‌تواند دستگاه را باطل کند.",
    "PC access created for @{u}.\nOne-time login code (valid 10 minutes): {c}":
        "دسترسی PC برای @{u} ساخته شد.\nکد ورود یک‌بارمصرف (اعتبار 10 دقیقه): {c}",

    # access codes
    "Generate access code": "ساخت کد دسترسی", "Single use": "یک‌بارمصرف", "7 days": "7 روز", "1 day": "1 روز",
    "30 days": "30 روز", "Approval": "تأیید", "Unlocks strategies": "استراتژی‌های قابل دسترسی",
    "Plan on join": "پلن هنگام عضویت", "Allow crypto exchange panel": "اجازه پنل صرافی کریپتو", "Generate code": "ساخت کد",
    "All codes": "همه کدها", "How people join and sign in": "نحوه عضویت و ورود", "Admin creates a code": "ادمین کد می‌سازد",
    "Generate on this screen. Only you can view or revoke codes. Codes are never emailed.":
        "در همین صفحه بسازید. فقط شما می‌توانید کدها را ببینید یا باطل کنید. کدها هرگز ایمیل نمی‌شوند.",
    "Member joins in the app": "عضو در اپ ثبت‌نام می‌کند",
    "Opens the app, taps Enter access code. Types the code (e.g. 7KQ-4M9-X2P). Creates username and password.":
        "اپ را باز می‌کند و «وارد کردن کد دسترسی» را می‌زند. کد را تایپ می‌کند (مثلاً 7KQ-4M9-X2P). نام کاربری و رمز می‌سازد.",
    "Returning sign-in": "ورود مجدد",
    "Username + password, or biometrics. New phone / forgot password: one-time login code from Users panel.":
        "نام کاربری و رمز یا بیومتریک. گوشی جدید یا فراموشی رمز: کد ورود یک‌بارمصرف از پنل کاربران.",
    "Access code": "کد دسترسی", "One-time login code (valid 10 minutes)": "کد ورود یک‌بارمصرف (اعتبار 10 دقیقه)",
    "No QR codes are used for sign-up or sign-in. Codes are typed or pasted, which keeps the flow simple and works on every device.":
        "برای ثبت‌نام و ورود از QR استفاده نمی‌شود. کدها تایپ یا جای‌گذاری می‌شوند که روی همه دستگاه‌ها کار می‌کند.",
    "Code copied.": "کد کپی شد.", "New code {c} (stored hashed + encrypted).": "کد جدید {c} (هش و رمزنگاری‌شده ذخیره شد).",
    "1 d": "1 روز", "3 d": "3 روز", "2 h": "2 ساعت", "6 h": "6 ساعت", "8 h": "8 ساعت", "5 m": "5 دقیقه",
    "3 users": "3 کاربر",
    "used": "استفاده‌شده", "expired": "منقضی", "7 d": "7 روز", "12 d": "12 روز", "2 d": "2 روز",
    "Pairs Spread": "Pairs Spread", "US30 Pullback": "US30 Pullback", "BTC Momentum": "BTC Momentum",

    # plans
    "Plan {n}": "پلن {n}", " days": " روز", "Name (English)": "نام (انگلیسی)", "Name (Persian)": "نام (فارسی)",
    "Price (you decide)": "قیمت (به انتخاب شما)", "Currency": "ارز", "Period (days)": "دوره (روز)",
    "Seats (max subscribers)": "ظرفیت (حداکثر مشترک)", "Shown and purchasable": "نمایش و قابل خرید",
    "Available from": "در دسترس از", "Available until": "در دسترس تا", "Included features": "امکانات شامل",
    "Mobile app signals": "سیگنال در اپ موبایل", "Crypto auto-trade": "ترید خودکار کریپتو",
    "PC MT5 auto-trade": "ترید خودکار MT5 روی PC", "Arbitrage strategies": "استراتژی‌های آربیتراژ",
    "Max exchanges": "حداکثر صرافی", "Strategies included": "استراتژی‌های شامل", "Description (EN / FA)": "توضیح (EN / FA)",
    "Save plan": "ذخیره پلن", "Preview in app": "پیش‌نمایش در اپ", "Plan saved. Open apps update within seconds.":
        "پلن ذخیره شد. اپ‌های باز در چند ثانیه بروز می‌شوند.",
    "Example values only. You define every price, period, seat limit and availability. Prices are in crypto (USDT shown).":
        "مقادیر فقط نمونه‌اند. قیمت، دوره، ظرفیت و دسترس‌پذیری را شما تعیین می‌کنید. قیمت‌ها به کریپتو است (USDT).",

    # payments
    "Revenue (30 d)": "درآمد (30 روز)", "Active subscriptions": "اشتراک‌های فعال", "of 43 members": "از 43 عضو",
    "Pending invoices": "فاکتورهای در انتظار", "awaiting payment": "منتظر پرداخت", "Expiring in 7 days": "انقضا تا 7 روز",
    "renewal reminders sent": "یادآوری تمدید ارسال شد", "Invoices": "فاکتورها", "crypto only": "فقط کریپتو",
    "Invoice": "فاکتور", "Payment methods": "روش‌های پرداخت", "Telegram payment bot": "ربات پرداخت تلگرام",
    "The bot is another client of the same payment engine. Chats are not end-to-end encrypted: invoice info only.":
        "ربات کلاینت دیگری از همان موتور پرداخت است. گفتگوها رمزنگاری سرتاسری ندارند: فقط اطلاعات فاکتور ارسال می‌شود.",
    "Bot settings": "تنظیمات ربات", "{p}, 30 days": "{p}، 30 روز", "{a} (unique per invoice)": "{a} (یکتا برای هر فاکتور)",
    "Mark paid (manual)": "علامت پرداخت (دستی)", "Cancel invoice": "لغو فاکتور",
    "Underpaid / late payments go to manual review.": "پرداخت ناقص یا دیرهنگام به بررسی دستی می‌رود.",

    # exchanges
    "Supported exchanges": "صرافی‌های پشتیبانی‌شده", "members choose from enabled ones": "اعضا از صرافی‌های فعال انتخاب می‌کنند",
    "How it works": "نحوه کار", "You pick which exchanges to offer and enable them here.": "شما صرافی‌های قابل ارائه را انتخاب و اینجا فعال می‌کنید.",
    "You upload each exchange's API documentation (PDF, OpenAPI, or links).": "مستندات API هر صرافی را بارگذاری می‌کنید (PDF، OpenAPI یا لینک).",
    "The program uses the docs to build and test that exchange's adapter.": "برنامه با این مستندات آداپتور آن صرافی را می‌سازد و تست می‌کند.",
    "Members see only enabled exchanges and a short key-creation guide.": "اعضا فقط صرافی‌های فعال و راهنمای کوتاه ساخت کلید را می‌بینند.",
    "A member connects with API key and secret (trade only, withdrawals off).": "عضو با کلید و رمز API متصل می‌شود (فقط معامله، برداشت خاموش).",
    "Other (custom)": "سایر (سفارشی)", "upload to add": "برای افزودن بارگذاری کنید", "uploaded": "بارگذاری شد",
    "missing": "موجود نیست", "v3 uploaded": "v3 بارگذاری شد", "v2 uploaded": "v2 بارگذاری شد",
    "Only exchanges whose adapter status is Ready can be connected by members.": "اعضا فقط به صرافی‌هایی با آداپتور «آماده» می‌توانند متصل شوند.",
    "API documentation": "مستندات API", "Drop PDF / JSON / MD here": "فایل PDF / JSON / MD را اینجا رها کنید",
    "Docs link (optional)": "لینک مستندات (اختیاری)", "Permissions the member's key must have": "مجوزهای لازم کلید عضو",
    "Spot and futures trading": "معامله اسپات و فیوچرز", "Withdrawals must be OFF": "برداشت باید خاموش باشد",
    "Server IP to allow": "IP سرور برای مجاز کردن", "Passphrase required": "عبارت عبور لازم است",
    "Key guide shown to members": "راهنمای کلید برای اعضا",
    "1. Open API Management on the exchange.\n2. Create a key; enable Reading and Trading.\n3. Leave Withdrawals OFF; add the server IP.\n4. Paste the key and secret in the app.":
        "۱. بخش مدیریت API صرافی را باز کنید.\n۲. یک کلید بسازید؛ خواندن و معامله را فعال کنید.\n۳. برداشت را خاموش بگذارید؛ IP سرور را اضافه کنید.\n۴. کلید و رمز را در اپ وارد کنید.",
    "Test with demo key": "تست با کلید دمو", "Save exchange": "ذخیره صرافی",
    "Ready - order, balance, permission check tested": "آماده - سفارش، موجودی و بررسی مجوز تست شد",
    "In development": "در حال توسعه", "Not started: upload API docs first": "شروع نشده: ابتدا مستندات API را بارگذاری کنید",
    "Adapter status": "وضعیت آداپتور", "Docs updates: upload a new version and re-run tests.": "بروزرسانی مستندات: نسخه جدید را بارگذاری و تست‌ها را دوباره اجرا کنید.",

    # app control
    "Broadcast news / notification": "ارسال خبر / اعلان", "Market update": "به‌روزرسانی بازار",
    "Gold volatility is high around the Fed speech.\nExpect lower scores and wider spreads until 19:00 UTC.":
        "نوسان طلا حوالی سخنرانی فدرال رزرو بالاست.\nتا ساعت 19:00 UTC انتظار امتیاز پایین‌تر و اسپرد بیشتر را داشته باشید.",
    "Send push": "ارسال پوش", "Published. Members see it in the bell inbox.": "منتشر شد. اعضا آن را در صندوق زنگوله می‌بینند.",
    "News and notifications": "اخبار و اعلان‌ها", "visible in app Profile > bell": "قابل مشاهده در اپ: پروفایل > زنگوله",
    "{a} / {d} / {r} read": "{a} / {d} / {r} خوانده", "Feature switches": "کلیدهای امکانات",
    "Crypto exchange panel": "پنل صرافی کریپتو", "Auto-trade for members (global)": "ترید خودکار برای اعضا (سراسری)",
    "PC client sign-in": "ورود کلاینت PC", "Arbitrage signals visible": "نمایش سیگنال‌های آربیتراژ",
    "Warning popup for scores below 40": "پنجره هشدار برای امتیاز زیر 40", "New sign-ups allowed": "ثبت‌نام جدید مجاز",
    "Plans and payments visible": "نمایش پلن‌ها و پرداخت‌ها", "Maintenance mode": "حالت نگهداری",
    "Versions and legal": "نسخه‌ها و قوانین", "Minimum mobile app": "حداقل نسخه اپ موبایل", "Minimum PC client": "حداقل نسخه کلاینت PC",
    "Terms version": "نسخه قوانین", "v3 (re-accept)": "v3 (تأیید مجدد)", "Maintenance message (EN / FA)": "پیام نگهداری (EN / FA)",
    "We will be back shortly.": "به زودی برمی‌گردیم.", "Changes reach open apps within seconds.": "تغییرات در چند ثانیه به اپ‌های باز می‌رسد.",
    "Defaults for new members": "پیش‌فرض اعضای جدید", "Maintenance 02:00 UTC": "نگهداری ساعت 02:00 UTC",
    "New strategy: ETH/BTC Arb": "استراتژی جدید: ETH/BTC Arb", "Exchange API change": "تغییر API صرافی",
    "Plans are now open": "پلن‌ها باز شدند", "Terms updated (v3)": "قوانین بروز شد (v3)",
    "Nov 15": "15 نوامبر", "Nov 12": "12 نوامبر", "Nov 10": "10 نوامبر", "Nov 01": "1 نوامبر", "Oct 28": "28 اکتبر",

    # legal
    "Documents": "اسناد", "New document": "سند جدید", "Acceptance": "پذیرش", "Terms of Service": "شرایط استفاده",
    "Privacy Policy": "حریم خصوصی", "Risk Disclaimer": "سلب مسئولیت ریسک", "Payment Terms": "شرایط پرداخت",
    "v{v} - EN + FA": "v{v} - EN + FA", "Title (English)": "عنوان (انگلیسی)", "Title (Persian)": "عنوان (فارسی)",
    "Body (English)": "متن (انگلیسی)", "Body (Persian)": "متن (فارسی)", "Publishing": "انتشار",
    "Require re-acceptance after publish": "نیاز به پذیرش مجدد پس از انتشار", "Show at sign-up (checkbox + link)": "نمایش هنگام ثبت‌نام (چک‌باکس + لینک)",
    "Effective date": "تاریخ اجرا", "Publish new version": "انتشار نسخه جدید", "{n} - v{v}  editing draft v{n2}": "{n} - v{v}  ویرایش پیش‌نویس v{n2}",
    "v{v} (draft)": "v{v} (پیش‌نویس)", "Published.": "منتشر شد.", "Published. Members must re-accept on next open.":
        "منتشر شد. اعضا در ورود بعدی باید دوباره بپذیرند.",
    "Members see the text in their language and accept it before using the app. Every acceptance is stored with version, time and device.":
        "اعضا متن را به زبان خود می‌بینند و پیش از استفاده می‌پذیرند. هر پذیرش با نسخه، زمان و دستگاه ذخیره می‌شود.",
    "Terms of Service v3": "شرایط استفاده v3", "Privacy Policy v2": "حریم خصوصی v2", "Risk Disclaimer v2": "سلب مسئولیت ریسک v2",

    # risk / settings
    "Execution limits": "محدودیت‌های اجرا", "never block publishing": "هرگز مانع انتشار نمی‌شوند",
    "Min score to auto-execute": "حداقل امتیاز برای اجرای خودکار", "Max open trades": "حداکثر معاملات باز",
    "Max daily loss": "حداکثر زیان روزانه", "Drawdown halt": "توقف در افت سرمایه", "Max risk per trade": "حداکثر ریسک هر معامله",
    "Spread flag above (pts)": "هشدار اسپرد بالای (پوینت)", "Safety controls": "کنترل‌های ایمنی",
    "Member exchange auto-trade": "ترید خودکار صرافی اعضا", "paused": "متوقف", "running": "در حال اجرا",
    "Pause all member exchange auto-trade": "توقف همه ترید خودکار صرافی اعضا",
    "Triggers for HALTED: kill switch, daily loss / drawdown limit, MT5 disconnected, model load error. Resume always returns to PAPER.":
        "عوامل توقف: توقف اضطراری، حد زیان روزانه / افت سرمایه، قطع MT5، خطای بارگذاری مدل. ادامه همیشه به حالت آزمایشی برمی‌گردد.",
    "Risk flags": "هشدارهای ریسک",
    "Spread, session, news, volatility, drawdown: shown on every signal and optionally penalize the score (capped at -15, breakdown shown).":
        "اسپرد، سشن، اخبار، نوسان، افت سرمایه: روی هر سیگنال نمایش داده می‌شوند و در صورت تمایل امتیاز را کم می‌کنند (حداکثر -15، با جزئیات).",
    "Appearance and language": "ظاهر و زبان", "Encryption and security": "رمزنگاری و امنیت",
    "Database encrypted at rest (AES-256)": "پایگاه داده رمزنگاری‌شده (AES-256)", "Field-level encryption for secrets": "رمزنگاری فیلدی برای اسرار",
    "Master key in Windows credential store": "کلید اصلی در مخزن اعتبار ویندوز", "TLS for all connections": "TLS برای همه اتصال‌ها",
    "Encrypted backups": "پشتیبان‌های رمزنگاری‌شده", "Key rotation": "چرخش کلید", "active": "فعال",
    "valid to 2027-02-10": "معتبر تا 2027-02-10", "last 02:00 today": "آخرین: 02:00 امروز", "due in 41 days": "41 روز دیگر",
    "Exchange secrets are write-only: stored encrypted, never shown or logged. Passwords use Argon2. Admin never sees a member password.":
        "اسرار صرافی فقط‌نوشتنی‌اند: رمزنگاری‌شده ذخیره و هرگز نمایش یا ثبت نمی‌شوند. رمزها با Argon2 هش می‌شوند. ادمین هرگز رمز عضو را نمی‌بیند.",
    "Rotate keys now": "چرخش کلیدها", "Backup now": "پشتیبان‌گیری", "Audit log": "گزارش ممیزی", "append-only": "فقط افزودنی",
    "Connections": "اتصال‌ها", "Webhook URL": "آدرس وبهوک", "MT5 terminal (admin)": "ترمینال MT5 (ادمین)",
    "connected - demo account": "متصل - حساب دمو", "Telegram bot": "ربات تلگرام", "Push (FCM)": "پوش (FCM)",
    "configured": "پیکربندی شده", "All connections healthy (checked 12 s ago)": "همه اتصال‌ها سالم‌اند (بررسی 12 ثانیه پیش)",

    # PC client
    "MT5 terminal": "ترمینال MT5", "Balance (local only)": "موجودی (فقط محلی)", "Reconnect": "اتصال مجدد",
    "Symbols map": "نگاشت نمادها", "Trade signals on my MT5": "معامله سیگنال‌ها روی MT5 من", "Risk per trade": "ریسک هر معامله",
    "Only trade signals with score of": "فقط سیگنال‌های با امتیاز", "Pause auto-trade": "توقف ترید خودکار",
    "Saved on this PC.": "روی همین رایانه ذخیره شد.", "Allowed strategies": "استراتژی‌های مجاز", "by plan and admin": "بر اساس پلن و ادمین",
    "Crypto - not in your plan": "کریپتو - در پلن شما نیست", "Signals and my executions": "سیگنال‌ها و اجراهای من",
    "My MT5": "MT5 من", "Skipped (expired)": "رد شد (منقضی)", "Skipped (score < {m})": "رد شد (امتیاز < {m})",
    "Orders use your own MT5 terminal and risk settings. The admin cannot see your MT5 password or place orders on your account.":
        "سفارش‌ها با ترمینال MT5 و تنظیمات ریسک خود شما ثبت می‌شوند. ادمین رمز MT5 شما را نمی‌بیند و نمی‌تواند روی حساب شما سفارش بگذارد.",
    "read only": "فقط خواندنی", "Pro until 2027-01-10": "حرفه‌ای تا 2027-01-10", "Change password": "تغییر رمز",
    "Sign out": "خروج", "Subscription": "اشتراک", "2027-01-10 (23 days left)": "2027-01-10 (23 روز مانده)",
    "Signals, crypto auto-trade, PC MT5 auto-trade": "سیگنال‌ها، ترید خودکار کریپتو، ترید خودکار MT5 روی PC",
    "Renew": "تمدید", "Change plan": "تغییر پلن",
}

# ---- v1.0 additions (real back end, sign-in, services) ----
FA.update({
    "(optional)": "(اختیاری)", "3 Expiry, entry and execution": "۳ انقضا، ورود و اجرا",
    "4 Signal simulator (sends a real alert to the webhook)": "۴ شبیه‌ساز سیگنال (یک هشدار واقعی به وبهوک می‌فرستد)",
    "A PC trader signs in to this program with their own account. They see only the panels their role and overrides allow, and use their own MT5.":
        "تریدر PC با حساب خودش وارد همین برنامه می‌شود، فقط پنل‌های مجاز نقش خود را می‌بیند و از MT5 خودش استفاده می‌کند.",
    "API answer: {r}": "پاسخ API: {r}", "API key": "کلید API", "API not reachable: {r}": "API در دسترس نیست: {r}",
    "API secret": "رمز API", "AUTOTRADE": "ترید خودکار", "Access": "دسترسی",
    "Active and visible strategies appear in the mobile app and PC clients automatically.":
        "استراتژی‌های فعال و قابل نمایش خودکار در اپ موبایل و کلاینت‌های PC دیده می‌شوند.",
    "Adapters are built and tested from the docs; Binance and Bybit are ready.":
        "آداپتورها از روی مستندات ساخته و تست می‌شوند؛ بایننس و بای‌بیت آماده‌اند.",
    "Add a description for members.": "برای اعضا توضیح بنویسید.", "Add exchange": "افزودن صرافی", "Add role": "افزودن نقش",
    "Add the bot to your channel as an admin. For a private chat, send /start to the bot and use your numeric chat id.":
        "ربات را ادمین کانال کنید. برای چت خصوصی، به ربات ‎/start بفرستید و شناسه عددی چت را وارد کنید.",
    "Add user": "افزودن کاربر", "Admin MT5 (Forex)": "MT5 ادمین (فارکس)",
    "Admin always has every permission. Other roles are editable. Per-user overrides sit in Users > Restrictions.":
        "ادمین همیشه همه مجوزها را دارد. بقیه نقش‌ها قابل ویرایش‌اند. استثناهای هر کاربر در کاربران > محدودیت‌ها است.",
    "Admin and PC traders sign in here.": "ادمین و تریدرهای PC از اینجا وارد می‌شوند.", "Admin username": "نام کاربری ادمین",
    "Admin: this PC runs the PSB server": "ادمین: این رایانه سرور PSB را اجرا می‌کند", "Alert message": "پیام هشدار",
    "Alert text copied (with the real secret).": "متن هشدار (با رمز واقعی) کپی شد.", "Approve account": "تأیید حساب",
    "Approved.": "تأیید شد.", "Archive": "بایگانی", "Auto (Binance + MT5)": "خودکار (بایننس + MT5)", "Back to list": "بازگشت به فهرست",
    "Bands only mean something after enough closed signals. A higher score should show a higher win rate.":
        "باندها پس از بسته شدن تعداد کافی سیگنال معنا پیدا می‌کنند. امتیاز بالاتر باید نرخ برد بالاتری نشان دهد.",
    "Banned. Sessions ended and auto-trade paused.": "مسدود شد. نشست‌ها بسته و ترید خودکار متوقف شد.",
    "Base win rate {p}%": "نرخ برد پایه ٪{p}", "Baseline score (no model yet)": "امتیاز پایه (هنوز مدلی نیست)",
    "Baseline score (no model)": "امتیاز پایه (بدون مدل)", "Binance only": "فقط بایننس", "Block PC client": "مسدود کردن کلاینت PC",
    "Block auto-trade": "مسدود کردن ترید خودکار", "Block exchange connection": "مسدود کردن اتصال صرافی", "Bot @{u} OK.": "ربات @{u} سالم است.",
    "Bot token (from @BotFather)": "توکن ربات (از @BotFather)", "BscScan API key (for BEP20)": "کلید API بی‌اس‌سی‌اسکن (برای BEP20)",
    "CLOSED": "بسته", "Cancel": "انصراف", "Chain watcher: {s}": "پایشگر بلاکچین: {s}", "Change my password": "تغییر رمز من",
    "Channel": "کانال", "Chat or channel ID": "شناسه چت یا کانال", "Check for updates at start": "بررسی آپدیت هنگام شروع",
    "Check now": "بررسی کن", "Check payments now": "بررسی پرداخت‌ها", "Checking...": "در حال بررسی...", "Choose a username": "یک نام کاربری انتخاب کنید",
    "Choose plan": "انتخاب پلن", "Client": "کلاینت", "Close": "بستن",
    "Closed signals per band (TP hit / all closed)": "سیگنال‌های بسته‌شده در هر باند (حد سود / کل بسته‌شده)",
    "Connect to a PSB server": "اتصال به سرور PSB", "Connected - mode {m}": "متصل - حالت {m}", "Continue": "ادامه", "Copied.": "کپی شد.",
    "Copy secret": "کپی رمز", "Create": "ساخت",
    "Create a new webhook secret? Every TradingView alert must be updated with it.":
        "رمز جدید وبهوک ساخته شود؟ همه هشدارهای TradingView باید با آن بروز شوند.",
    "Create a strategy first: models belong to a strategy.": "ابتدا یک استراتژی بسازید: هر مدل به یک استراتژی تعلق دارد.",
    "Create account": "ساخت حساب", "Create admin and continue": "ساخت ادمین و ادامه", "Created": "ساخته شد",
    "Ctrl+click rows to compare. One ACTIVE model per strategy.": "برای مقایسه با Ctrl روی ردیف‌ها کلیک کنید. هر استراتژی یک مدل فعال دارد.",
    "Current password": "رمز فعلی", "Current version": "نسخه فعلی", "Dataset": "داده", "Dataset saved.": "داده ذخیره شد.",
    "Datasets": "داده‌ها", "Days": "روز", "Delete": "حذف", "Delete the selected training file?": "فایل آموزشی انتخاب‌شده حذف شود؟",
    "Delete this code? Accounts made with it are kept.": "این کد حذف شود؟ حساب‌هایی که با آن ساخته شده‌اند می‌مانند.",
    "Delete this item for everyone?": "این مورد برای همه حذف شود؟", "Delete this model and its file?": "این مدل و فایلش حذف شود؟",
    "Delete this strategy? If it already has signals it is disabled and hidden instead, so history is kept.":
        "این استراتژی حذف شود؟ اگر سیگنال داشته باشد به‌جای حذف، غیرفعال و پنهان می‌شود تا تاریخچه بماند.",
    "Deleted.": "حذف شد.", "Demo feed (testing)": "قیمت آزمایشی (تست)", "Description": "توضیح", "Disable": "غیرفعال‌سازی",
    "Disabled: new alerts are rejected.": "غیرفعال شد: هشدارهای جدید رد می‌شوند.", "Done. Saved as {n} (SHADOW).": "انجام شد. با نام {n} ذخیره شد (سایه).",
    "Download and install": "دانلود و نصب", "Download the update, close PSB and restart it?": "آپدیت دانلود شود، PSB بسته و دوباره باز شود؟",
    "Downloading...": "در حال دانلود...",
    "Each invoice gets a unique amount (e.g. 49.0003 USDT) so payments to your address are matched automatically. TRC20 uses TronGrid, BEP20 uses BscScan.":
        "هر فاکتور مبلغ یکتا دارد (مثلاً 49.0003 USDT) تا پرداخت‌ها به آدرس شما خودکار تطبیق داده شوند. TRC20 از TronGrid و BEP20 از BscScan استفاده می‌کند.",
    "Edit": "ویرایش", "Email / Discord: planned for later.": "ایمیل / دیسکورد: برای بعد.", "Enabled": "فعال",
    "Encrypted backup saved: {p}": "پشتیبان رمزنگاری‌شده ذخیره شد: {p}",
    "End all sessions of @{u} and create a one-time login code?": "همه نشست‌های @{u} بسته و کد ورود یک‌بارمصرف ساخته شود؟",
    "Excel or CSV with features and a TRUE/FALSE result column. Splits are time-ordered; leakage is flagged. Set each column's role below, then save.":
        "اکسل یا CSV با ویژگی‌ها و ستون نتیجه TRUE/FALSE. تقسیم به ترتیب زمان است و نشت اطلاعات علامت‌گذاری می‌شود. نقش هر ستون را تعیین و ذخیره کنید.",
    "Exchange keys": "کلیدهای صرافی", "Exchange order size (USDT x risk %)": "حجم سفارش صرافی (USDT × ٪ریسک)",
    "Execution venue": "محل اجرا", "Expires after": "انقضا پس از", "Expiry and execution": "انقضا و اجرا", "Export": "خروجی",
    "Export CSV": "خروجی CSV", "Exported.": "خروجی گرفته شد.", "Features (JSON)": "ویژگی‌ها (JSON)",
    "Field encryption (AES-256-GCM)": "رمزنگاری فیلدها (AES-256-GCM)",
    "First run: create the admin account. Keep this password safe.": "اولین اجرا: حساب ادمین را بسازید و رمز را امن نگه دارید.",
    "GitHub token (read access)": "توکن گیت‌هاب (دسترسی خواندن)", "Grant": "اعطا", "Grant plan": "اعطای پلن", "High": "زیاد",
    "How will this PC be used?": "این رایانه چگونه استفاده می‌شود؟", "I have read and accept": "خواندم و می‌پذیرم",
    "Imported as a draft.": "به صورت پیش‌نویس وارد شد.",
    "Install the program on the trader's PC; they sign in with this username and code.":
        "برنامه را روی رایانه تریدر نصب کنید؛ با این نام کاربری و کد وارد می‌شود.",
    "Join with an access code": "عضویت با کد دسترسی", "Key (used in alerts)": "کلید (در هشدارها)", "Key OK: {p}": "کلید سالم است: {p}",
    "Keys removed.": "کلیدها حذف شدند.", "Last check: {s}": "آخرین بررسی: {s}", "Last encrypted backup": "آخرین پشتیبان رمزنگاری‌شده",
    "Last key rotation": "آخرین چرخش کلید", "Locked": "قفل", "Login": "شماره حساب", "Lot size": "حجم لات", "Low": "کم",
    "Low scores are always published. The minimum score only decides auto-execution.":
        "امتیازهای پایین همیشه منتشر می‌شوند. حداقل امتیاز فقط اجرای خودکار را تعیین می‌کند.",
    "MT5 lot per signal": "لات MT5 برای هر سیگنال", "MT5 not connected on this PC.": "MT5 روی این رایانه متصل نیست.",
    "MT5 only": "فقط MT5", "MT5 terminal (this PC)": "ترمینال MT5 (این رایانه)", "MT5: {s}": "MT5: {s}",
    "Maintenance message": "پیام نگهداری", "Master key protection": "محافظت کلید اصلی", "Medium": "متوسط", "Member joins": "عضو ثبت‌نام می‌کند",
    "Members' exchanges (crypto)": "صرافی‌های اعضا (کریپتو)", "Message is empty": "پیام خالی است", "Messages sent": "پیام‌های ارسالی",
    "Min score to auto-execute (global floor)": "حداقل امتیاز اجرای خودکار (کف سراسری)",
    "Model attached (optional: baseline score until then)": "مدل متصل (اختیاری؛ تا آن زمان امتیاز پایه)",
    "Model is ACTIVE: new signals of this strategy use it.": "مدل فعال شد: سیگنال‌های جدید این استراتژی از آن استفاده می‌کنند.",
    "Name is required": "نام الزامی است", "New code (copied to the clipboard):": "کد جدید (در کلیپ‌بورد کپی شد):",
    "New invoice": "فاکتور جدید", "New password (8+ characters)": "رمز جدید (حداقل ۸ کاراکتر)", "New secret": "رمز جدید",
    "No LABEL column selected": "ستون برچسب انتخاب نشده", "No closed signals yet": "هنوز سیگنال بسته‌شده‌ای نیست",
    "No invoices yet.": "هنوز فاکتوری نیست.",
    "No live price source for this symbol (connect MT5 for Forex).": "منبع قیمت زنده برای این نماد نیست (برای فارکس MT5 را متصل کنید).",
    "No members yet.": "هنوز عضوی نیست.", "No models yet. Train one in Train.": "هنوز مدلی نیست. در بخش آموزش بسازید.",
    "No price": "قیمتی نیست",
    "No signals yet. Signals appear here when TradingView (or the simulator in the strategy editor) sends an alert.":
        "هنوز سیگنالی نیست. وقتی TradingView (یا شبیه‌ساز ویرایشگر استراتژی) هشدار بفرستد، اینجا نمایش داده می‌شود.",
    "No strategies yet.": "هنوز استراتژی‌ای نیست.",
    "No strategies yet. Create one to start receiving signals.": "هنوز استراتژی‌ای نیست. برای دریافت سیگنال یکی بسازید.",
    "No training files yet. Upload an Excel or CSV file.": "هنوز فایل آموزشی نیست. یک فایل اکسل یا CSV بارگذاری کنید.",
    "No users match.": "کاربری پیدا نشد.", "Not started": "شروع نشده", "Nothing published yet.": "هنوز چیزی منتشر نشده.",
    "ON, min score {s}": "روشن، حداقل امتیاز {s}",
    "Old sessions were ended. The member must set a new password.": "نشست‌های قبلی بسته شد. عضو باید رمز جدید تعیین کند.",
    "Older clients are asked to update before they can sign in.": "کلاینت‌های قدیمی‌تر قبل از ورود باید بروز شوند.",
    "One-time login code for {u} (valid 10 minutes):": "کد ورود یک‌بارمصرف برای {u} (اعتبار ۱۰ دقیقه):",
    "Open": "باز کردن", "Open Publish": "باز کردن انتشار", "Open data folder": "باز کردن پوشه داده", "Open in Models": "نمایش در مدل‌ها",
    "Opens the program (or the app), chooses Join with an access code, types the code and creates a username and password.":
        "برنامه (یا اپ) را باز می‌کند، «عضویت با کد دسترسی» را انتخاب، کد را تایپ و نام کاربری و رمز می‌سازد.",
    "Orders": "سفارش‌ها",
    "PAPER orders are recorded fills without a broker. DEMO and LIVE orders go to MT5 or the members' exchanges. No duplicate orders per signal and account.":
        "سفارش‌های آزمایشی بدون بروکر ثبت می‌شوند. سفارش‌های دمو و واقعی به MT5 یا صرافی اعضا می‌روند. برای هر سیگنال و حساب سفارش تکراری ثبت نمی‌شود.",
    "PC CLIENT": "کلاینت PC", "PC client": "کلاینت PC", "PC trader: connect to my admin's PSB server": "تریدر PC: اتصال به سرور PSB ادمین",
    "PSB server address": "آدرس سرور PSB", "PSB server address (PC traders; empty on the admin PC)": "آدرس سرور PSB (برای تریدرهای PC؛ روی رایانه ادمین خالی)",
    "Paid. The subscription started.": "پرداخت شد. اشتراک شروع شد.", "Password": "رمز عبور", "Password (8+ characters)": "رمز عبور (حداقل ۸ کاراکتر)",
    "Password (8+ characters, leave empty to send a one-time code)": "رمز عبور (حداقل ۸ کاراکتر؛ خالی = ارسال کد یک‌بارمصرف)",
    "Password changed.": "رمز تغییر کرد.", "Password or one-time login code": "رمز عبور یا کد ورود یک‌بارمصرف",
    "Passwords (Argon2id)": "رمزها (Argon2id)", "Payment bot is OFF": "ربات پرداخت خاموش است", "Payment bot is ON": "ربات پرداخت روشن است",
    "Payment bot token": "توکن ربات پرداخت", "Plan saved.": "پلن ذخیره شد.", "Port": "پورت", "Price feed": "منبع قیمت", "Prices": "قیمت‌ها",
    "Public URL": "آدرس عمومی", "Publish this version? Members will see it on their next open.": "این نسخه منتشر شود؟ اعضا در ورود بعدی آن را می‌بینند.",
    "Published": "منتشر شد",
    "Push notifications (FCM) are configured with the Android app (phase 2).": "اعلان پوش (FCM) همراه اپ اندروید (فاز ۲) تنظیم می‌شود.",
    "Re-encrypt every secret with a new key?": "همه اسرار با کلید جدید دوباره رمزنگاری شوند؟", "Reason (shown to members)": "دلیل (به اعضا نمایش داده می‌شود)",
    "Ref / error": "شناسه / خطا", "Reliability error": "خطای اعتمادپذیری",
    "Renew or change your plan with the payment bot (/pay, /renew) or ask your admin.": "تمدید یا تغییر پلن با ربات پرداخت (/pay، /renew) یا از طریق ادمین.",
    "Repeat password": "تکرار رمز", "Repository": "مخزن", "Resume auto-trade": "ادامه ترید خودکار", "Risk level": "سطح ریسک", "Role name": "نام نقش",
    "SHADOW: the model scores in the background for comparison but does not decide anything. ACTIVE: its score is published with every new signal.":
        "سایه: مدل در پس‌زمینه برای مقایسه امتیاز می‌دهد ولی تصمیمی نمی‌گیرد. فعال: امتیازش با هر سیگنال جدید منتشر می‌شود.",
    "Sample dataset (synthetic)": "داده نمونه (ساختگی، برای تست)", "Save and connect": "ذخیره و اتصال", "Save and restart": "ذخیره و راه‌اندازی مجدد",
    "Save column roles": "ذخیره نقش ستون‌ها", "Save methods": "ذخیره روش‌ها", "Save password": "ذخیره رمز", "Save the bot token first.": "ابتدا توکن ربات را ذخیره کنید.",
    "Save the strategy first.": "ابتدا استراتژی را ذخیره کنید.", "Saved": "ذخیره شده", "Saved.": "ذخیره شد.",
    "Scores are calibrated on the validation slice: a score of 70 is about a 70% win rate.": "امتیازها روی بخش اعتبارسنجی کالیبره می‌شوند: امتیاز 70 یعنی حدود ٪70 نرخ برد.",
    "Scores are calibrated probabilities: a score of 70 is about a 70% historical win rate.": "امتیازها احتمال کالیبره‌شده‌اند: امتیاز 70 یعنی حدود ٪70 نرخ برد تاریخی.",
    "Secret": "رمز", "Select two or more models (Ctrl+click).": "دو مدل یا بیشتر انتخاب کنید (Ctrl+کلیک).", "Send": "ارسال",
    "Send exactly {a} to:": "دقیقاً {a} را ارسال کنید به:", "Send push / Telegram": "ارسال پوش / تلگرام", "Send signal": "ارسال سیگنال",
    "Send this to the member. In the payment bot they type:": "این را برای عضو بفرستید. در ربات پرداخت تایپ می‌کند:", "Sent.": "ارسال شد.",
    "Server error: {e}": "خطای سرور: {e}", "Server: {s}": "سرور: {s}", "Sessions ended.": "نشست‌ها بسته شدند.", "Set a new password": "تعیین رمز جدید",
    "Sign in": "ورود", "Sign out of PSB?": "از PSB خارج می‌شوید؟", "Sign-ins": "ورودها",
    "Signal published with score {score} ({reason}).": "سیگنال با امتیاز {score} منتشر شد ({reason}).",
    "Signals only (no auto-trade)": "فقط سیگنال (بدون ترید خودکار)",
    "Spread above the limit and alerts marked as news each lower the score by 5 (total penalty capped at -15). The breakdown is shown on every signal.":
        "اسپرد بالاتر از حد و هشدارهای زمان اخبار هر کدام ۵ امتیاز کم می‌کنند (حداکثر -15). جزئیات روی هر سیگنال نمایش داده می‌شود.",
    "Stored hashed for lookup and encrypted for your view.": "برای جستجو هش و برای نمایش به شما رمزنگاری‌شده ذخیره شد.",
    "Strategy (the model scores its signals)": "استراتژی (مدل سیگنال‌های آن را امتیاز می‌دهد)", "Strategy editor": "ویرایشگر استراتژی",
    "Takes effect at the next sign-in.": "در ورود بعدی اعمال می‌شود.", "Telegram and push": "تلگرام و پوش",
    "Telegram bot and channel are set in Publish.": "ربات و کانال تلگرام در بخش انتشار تنظیم می‌شوند.", "Telegram link code": "کد اتصال تلگرام",
    "Telegram posting is OFF": "ارسال به تلگرام خاموش است", "Telegram posting is ON": "ارسال به تلگرام روشن است", "Terminal path": "مسیر ترمینال",
    "Test a key": "تست کلید", "Test connection": "تست اتصال", "Test predict": "تست پیش‌بینی",
    "Testing a key checks its permissions on the exchange (read / trade / withdrawals). Keys that can withdraw are refused. Use testnet keys to test safely.":
        "تست کلید مجوزهای آن را روی صرافی بررسی می‌کند (خواندن / معامله / برداشت). کلیدهای دارای برداشت رد می‌شوند. برای تست امن از کلید تست‌نت استفاده کنید.",
    "Testing...": "در حال تست...", "Testnet key": "کلید تست‌نت",
    "The PC trader signs in with the one-time code, then sets a password. Their MT5 login never leaves their PC.":
        "تریدر PC با کد یک‌بارمصرف وارد و سپس رمز تعیین می‌کند. ورود MT5 او هرگز از رایانه‌اش خارج نمی‌شود.",
    "The admin's risk cap and plan limits always apply.": "سقف ریسک ادمین و محدودیت‌های پلن همیشه اعمال می‌شوند.",
    "The chain watcher marks it paid automatically.": "پایشگر بلاکچین آن را خودکار پرداخت‌شده علامت می‌زند.",
    "The same compact text goes to Telegram and the app. Scores below 40 get a warning mark.": "همین متن فشرده به تلگرام و اپ می‌رود. امتیازهای زیر 40 علامت هشدار می‌گیرند.",
    "The user signs in with this code and then sets a password.": "کاربر با این کد وارد و سپس رمز تعیین می‌کند.",
    "The webhook server is not running (Settings > Connections).": "سرور وبهوک اجرا نمی‌شود (تنظیمات > اتصال‌ها).",
    "Timeframe": "تایم‌فریم", "Title is required.": "عنوان الزامی است.", "Token": "توکن", "TradingView URL: {u}": "آدرس TradingView: {u}",
    "Train a model to see AUC, precision, recall, the confusion matrix and the win rate per score band.":
        "یک مدل آموزش دهید تا AUC، دقت، بازیابی، ماتریس درهم‌ریختگی و نرخ برد هر باند را ببینید.",
    "Training failed: {e}": "آموزش ناموفق بود: {e}", "Training...": "در حال آموزش...", "Transaction hash (optional)": "هش تراکنش (اختیاری)",
    "Type the code your admin gave you, e.g. 7KQ-4M9-X2P.": "کدی را که ادمین داده تایپ کنید، مثلاً 7KQ-4M9-X2P.", "USERS": "کاربران",
    "Unbanned.": "رفع مسدودی شد.", "Update {v} is available: Settings > Updates": "آپدیت {v} آماده است: تنظیمات > آپدیت‌ها", "Updates": "آپدیت‌ها",
    "Updates come from GitHub Releases, are verified with SHA-256 and installed after the program closes; it then restarts. Your data folder is never touched.":
        "آپدیت‌ها از GitHub Releases می‌آیند، با SHA-256 بررسی و پس از بسته شدن برنامه نصب می‌شوند و برنامه دوباره باز می‌شود. پوشه داده شما دست نمی‌خورد.",
    "Upload PDF / JSON / MD": "بارگذاری PDF / JSON / MD", "Upload a training file first.": "ابتدا یک فایل آموزشی بارگذاری کنید.", "Uploaded.": "بارگذاری شد.",
    "Use live price": "استفاده از قیمت زنده",
    "Use this to test the full pipeline without TradingView: scoring, publishing, Telegram, status tracking and execution (in the current mode).":
        "با این بخش کل مسیر را بدون TradingView تست کنید: امتیازدهی، انتشار، تلگرام، پیگیری وضعیت و اجرا (در حالت فعلی).",
    "Username + password. New device or forgot password: a one-time login code from the Users panel.":
        "نام کاربری و رمز. دستگاه جدید یا فراموشی رمز: کد ورود یک‌بارمصرف از پنل کاربران.",
    "Valid 10 minutes. Links @{u} to their Telegram.": "اعتبار ۱۰ دقیقه. @{u} را به تلگرامش وصل می‌کند.",
    "Valid while price stays within {p}% of entry ({lo} - {hi}). Now {a}% away.": "تا وقتی معتبر است که قیمت در ٪{p} ورود بماند ({lo} - {hi}). اکنون ٪{a} فاصله.",
    "Version {v} is available.": "نسخه {v} آماده است.", "Versions and maintenance": "نسخه‌ها و نگهداری", "Volume": "حجم",
    "Waiting for events...": "در انتظار رویدادها...", "Webhook URL for TradingView": "آدرس وبهوک برای TradingView", "Webhook answered: {r}": "پاسخ وبهوک: {r}",
    "Webhook server": "سرور وبهوک", "Welcome to PSB": "به PSB خوش آمدید", "Yes": "بله",
    "You define every price, period, seat limit and availability. Prices are in crypto.": "قیمت، دوره، ظرفیت و دسترس‌پذیری را شما تعیین می‌کنید. قیمت‌ها به کریپتو است.",
    "You have the latest version.": "آخرین نسخه را دارید.", "You signed in with a one-time code. Choose a new password.": "با کد یک‌بارمصرف وارد شدید. رمز جدید انتخاب کنید.",
    "Your MT5 login and password are stored encrypted on this PC only.": "شماره حساب و رمز MT5 فقط روی همین رایانه و رمزنگاری‌شده ذخیره می‌شوند.",
    "active model per strategy": "مدل فعال هر استراتژی", "all": "همه", "all (comma-separated keys to limit)": "همه (برای محدود کردن کلیدها را با کاما جدا کنید)",
    "allowed": "مجاز", "awaiting payment or review": "منتظر پرداخت یا بررسی", "banned": "مسدود", "baseline (no model yet)": "پایه (هنوز مدلی نیست)",
    "conf": "تأیید", "days": "روز", "e.g. Friends batch 4": "مثلاً دوستان - دسته ۴", "failed": "ناموفق", "invalidated by admin": "ابطال توسط ادمین",
    "no cap": "بدون سقف", "no model": "بدون مدل", "no strategies yet": "هنوز استراتژی‌ای نیست", "none": "هیچ",
    "not available for this module": "برای این ماژول در دسترس نیست", "not configured": "تنظیم نشده", "not in your plan": "در پلن شما نیست",
    "not yet": "هنوز نه", "of {n} members": "از {n} عضو", "ok": "موفق", "paid invoices": "فاکتورهای پرداخت‌شده", "plan default": "پیش‌فرض پلن",
    "queued": "در صف", "received": "دریافت شد", "receiving address": "آدرس دریافت", "renewal reminders": "یادآوری تمدید", "suspended": "تعلیق",
    "terminal64.exe path (optional)": "مسیر terminal64.exe (اختیاری)", "this PC": "همین رایانه", "unchanged": "بدون تغییر", "until": "تا",
    "vs {p} all": "در برابر {p} کل", "your server's public IP": "IP عمومی سرور شما", "{n} open": "{n} باز", "{n} values re-encrypted.": "{n} مقدار دوباره رمزنگاری شد.",
    "Signals": "سیگنال‌ها", "Strategies": "استراتژی‌ها", "Models": "مدل‌ها", "PC users": "کاربران PC",
    # engine / auth messages
    "Wrong username or password": "نام کاربری یا رمز اشتباه است", "Username already exists": "این نام کاربری وجود دارد",
    "Password must be at least 8 characters": "رمز باید حداقل ۸ کاراکتر باشد", "Passwords do not match": "رمزها یکسان نیستند",
    "Username: letters, digits, _ and . only": "نام کاربری: فقط حروف، عدد، _ و .", "This account is suspended": "این حساب تعلیق است",
    "Your account is waiting for admin approval": "حساب شما منتظر تأیید ادمین است", "Too many attempts. Try again in a few minutes.": "تلاش زیاد. چند دقیقه دیگر دوباره امتحان کنید.",
    "This code is not valid, used up, revoked or expired": "این کد معتبر نیست، تمام شده، باطل یا منقضی شده",
    "Account created. Sign in now.": "حساب ساخته شد. اکنون وارد شوید.", "Account created. Wait for the admin to approve it, then sign in.": "حساب ساخته شد. پس از تأیید ادمین وارد شوید.",
    "You cannot block your own account": "نمی‌توانید حساب خودتان را مسدود کنید", "You cannot delete your own account": "نمی‌توانید حساب خودتان را حذف کنید",
    "Only exchanges whose adapter status is Ready can be enabled": "فقط صرافی‌هایی با آداپتور آماده قابل فعال‌سازی‌اند",
    "strategy needs a style and a test alert before activation": "استراتژی پیش از فعال‌سازی به سبک و هشدار آزمایشی نیاز دارد",
    "Admin always has every permission": "ادمین همیشه همه مجوزها را دارد",
    "This payment method is off or has no receiving address (Payments > Payment methods)": "این روش پرداخت خاموش است یا آدرس دریافت ندارد (پرداخت‌ها > روش‌های پرداخت)",
    "Joining with a code is done on the admin PC or in the mobile app. Ask your admin for a username and one-time code.":
        "عضویت با کد روی رایانه ادمین یا در اپ موبایل انجام می‌شود. از ادمین نام کاربری و کد یک‌بارمصرف بگیرید.",
    "Display name": "نام نمایشی", "Risk flags": "هشدارهای ریسک", "Grant plan ": "اعطای پلن",
    # status reasons
    "Published": "منتشر شد", "Take profit touched": "حد سود لمس شد", "Stop loss touched": "حد ضرر لمس شد",
    "Max age reached": "حداکثر عمر سیگنال رسید", "Invalidated by admin": "ابطال توسط ادمین",
    "Market entry within tolerance": "ورود مارکت در محدوده مجاز",
    "Take profit touched before entry (move missed)": "حد سود پیش از ورود لمس شد (حرکت از دست رفت)",
    "Stop loss touched before entry (setup invalid)": "حد ضرر پیش از ورود لمس شد (ستاپ نامعتبر)",
    "Low risk ": "ریسک کم", "Medium risk ": "ریسک متوسط", "High risk ": "ریسک بالا", "Low risk": "ریسک کم",
})


# Launch update (v1.1.0): default admin bootstrap
FA.update({
    "Default admin created": "ادمین پیش\u200cفرض ساخته شد",
    "Admin sign-up is disabled. A default admin account was created in the database:":
        "ثبت\u200cنام ادمین غیرفعال است. یک اکانت ادمین پیش\u200cفرض در دیتابیس ساخته شد:",
    "Sign in with it now; you must set a new password. Then create your own admin in Users and delete this default account.":
        "الان با آن وارد شوید؛ باید رمز جدیدی تعیین کنید. سپس در بخش کاربران، ادمین خودتان را بسازید و این اکانت پیش\u200cفرض را حذف کنید.",
})
FA.update({
    "Source: {k} ({p})": "منبع: {k} ({p})",
    "Reset to default": "بازگشت به پیش\u200cفرض",
    "Reset to the bundled server URL. Restart PSB to apply.": "آدرس سرور به پیش\u200cفرض برگشت. برای اعمال، PSB را دوباره اجرا کنید.",
    "Saved server unreachable; using the bundled server URL.": "سرور ذخیره\u200cشده در دسترس نیست؛ از آدرس پیش\u200cفرض استفاده می\u200cشود.",
    "Server saved. Restart PSB to reconnect.": "سرور ذخیره شد. برای اتصال دوباره، PSB را دوباره اجرا کنید.",
})
FA.update({
    "Not available yet in online mode": "در حالت آنلاین هنوز در دسترس نیست",
})
FA.update({
    "Delete @{u}? They lose access and their exchange keys are removed. Payment and subscription history is kept.":
        "حساب @{u} حذف شود؟ دسترسی کاربر قطع و کلیدهای صرافی او پاک می\u200cشود. سوابق پرداخت و اشتراک حفظ می\u200cشود.",
})
FA.update({
    "Webhook URL: {u}": "آدرس وب‌هوک: {u}",
    "Copy webhook URL": "کپی آدرس وب‌هوک",
    "Webhook URL copied.": "آدرس وب‌هوک کپی شد.",
    "Server tracker: no cron run recorded yet.": "رهگیر سرور: هنوز اجرای کرون ثبت نشده است.",
    "Server tracker: last run {t} ({m} min ago), {n} open, {k} transitions":
        "رهگیر سرور: آخرین اجرا {t} ({m} دقیقه پیش)، {n} باز، {k} تغییر وضعیت",
    "TradingView alert message": "پیام هشدار تریدینگ‌ویو",
    "Webhook URL": "آدرس وب‌هوک",
    "Signal alert": "هشدار سیگنال",
    "Price alert (one per symbol, on bar close)": "هشدار قیمت (یک‌بار برای هر نماد، در بسته‌شدن کندل)",
    "Close alert": "هشدار بستن",
    "Replace sl/tp with your strategy levels; map features to your Pine plots.":
        "حد ضرر/سود را با سطوح استراتژی خود جایگزین کنید؛ ویژگی‌ها را به plot های Pine متصل کنید.",
    "Copy": "کپی",
    "Copied.": "کپی شد.",
    "Close": "بستن",
})
FA.update({
    "In Pine, plot the stop and target as plots named \"SL\" and \"TP\", and each model feature as a plot with the same name. The secret is WEBHOOK_SECRET from the server config.php.":
        "در Pine حد ضرر و حد سود را با plot هایی به نام \"SL\" و \"TP\" رسم کنید و هر ویژگی مدل را با plot همنام. رمز همان WEBHOOK_SECRET در config.php سرور است.",
})
