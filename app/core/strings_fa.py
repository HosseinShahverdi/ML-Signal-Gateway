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
