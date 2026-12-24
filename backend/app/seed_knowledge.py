from __future__ import annotations

from sqlalchemy.orm import Session

from .models import KnowledgeArticle, KnowledgeReference

ACCESSED = "2026-12-18"

ARTICLES = [
    {
        "slug": "lithium-ion-battery-aging", "category": "smartphone",
        "title_en": "How lithium-ion batteries age", "title_ar": "كيف تتقادم بطاريات الليثيوم-أيون",
        "summary_en": "Capacity loss, heat and swelling in rechargeable lithium-ion batteries.",
        "summary_ar": "فقدان السعة والحرارة والانتفاخ في بطاريات الليثيوم-أيون القابلة للشحن.",
        "body_en": "A lithium-ion battery stores energy by moving lithium ions between two electrodes. Capacity falls gradually with charge cycles, age and high temperature. Fast charging and heavy use generate heat, which speeds up aging. A battery that swells, smells unusual or becomes very hot is a safety hazard. Stop charging it and let a qualified technician handle it. Do not puncture, bend or squeeze a swollen battery.",
        "body_ar": "تخزن بطارية الليثيوم-أيون الطاقة بانتقال أيونات الليثيوم بين قطبين. تقل السعة تدريجياً مع دورات الشحن والعمر وارتفاع الحرارة. يولّد الشحن السريع والاستخدام الثقيل حرارة تسرّع التقادم. البطارية المنتفخة أو ذات الرائحة الغريبة أو الشديدة السخونة تشكل خطراً على السلامة. أوقف شحنها ودع فنياً مؤهلاً يتعامل معها. لا تثقب البطارية المنتفخة أو تثنها أو تضغط عليها.",
        "tags": ["battery", "charging", "age", "swollen", "heat", "بطارية", "شحن", "انتفاخ", "حرارة"],
        "refs": [
            ("How Lithium-ion Batteries Work", "U.S. Department of Energy", "https://www.energy.gov/energysaver/articles/how-lithium-ion-batteries-work"),
            ("BU-808: How to Prolong Lithium-based Batteries", "Battery University", "https://batteryuniversity.com/article/bu-808-how-to-prolong-lithium-based-batteries"),
            ("Battery Safety Education", "U.S. Consumer Product Safety Commission", "https://www.cpsc.gov/Safety-Education/Safety-Education-Centers/Batteries"),
        ],
    },
    {
        "slug": "smartphone-display-and-touch", "category": "smartphone",
        "title_en": "Display cracks, lines and touch problems", "title_ar": "شقوق الشاشة وخطوطها ومشاكل اللمس",
        "summary_en": "External signs and limits of photo-based screen diagnosis.",
        "summary_ar": "العلامات الظاهرة وحدود تشخيص الشاشة من الصور.",
        "body_en": "A phone display is a stack of cover glass, touch sensor and display panel. Impact can crack the cover glass, damage the touch layer or break the panel. Lines, black patches or flicker usually point to panel or connector damage. Touch that fails only in one area can come from the digitizer. A photo can show cracks or discoloration, but it cannot prove whether the panel or its connector is faulty. A technician can run a touch test and inspect the assembly before replacing parts.",
        "body_ar": "شاشة الهاتف طبقات من الزجاج الخارجي ومستشعر اللمس ولوحة العرض. قد تؤدي الصدمة إلى كسر الزجاج أو إتلاف طبقة اللمس أو كسر اللوحة. تشير الخطوط أو البقع السوداء أو الوميض عادة إلى تلف اللوحة أو الموصل. فقدان اللمس في منطقة واحدة قد يأتي من طبقة اللمس. تُظهر الصورة الشقوق أو تغير اللون، لكنها لا تثبت هل العطل في اللوحة أم موصلها. يستطيع الفني إجراء اختبار لمس وفحص المجموعة قبل استبدال الأجزاء.",
        "tags": ["display", "screen", "touch", "crack", "lines", "شاشة", "لمس", "كسر", "خطوط"],
        "refs": [
            ("iPhone Repair and Service", "Apple Support", "https://support.apple.com/iphone/repair"),
            ("Product Support", "Samsung", "https://www.samsung.com/us/support/"),
        ],
    },
    {
        "slug": "smartphone-charging-problems", "category": "smartphone",
        "title_en": "Intermittent charging and port checks", "title_ar": "الشحن المتقطع وفحص المنفذ",
        "summary_en": "Common external causes and safe checks for charging problems.",
        "summary_ar": "الأسباب الخارجية الشائعة والفحوص الآمنة لمشاكل الشحن.",
        "body_en": "Charging depends on the cable, power adapter, port, charging flex cable, battery and power management circuit. Intermittent charging often starts with a worn cable, debris in the port or a loose connector. Test with a known good cable and adapter first. Do not insert metal objects into the port. If the phone becomes hot while charging, stop and use a qualified technician. Only a proper electrical measurement can confirm a port or board fault.",
        "body_ar": "يعتمد الشحن على الكابل ومحول الطاقة والمنفذ وكابل الشحن المرن والبطارية ودائرة إدارة الطاقة. غالباً ما يبدأ الشحن المتقطع بكابل متآكل أو أوساخ في المنفذ أو موصل مرتخٍ. اختبر أولاً بكابل ومحول جيدين معروفين. لا تدخل أجساماً معدنية في المنفذ. إذا سخن الهاتف أثناء الشحن فأوقفه واستعن بفني مؤهل. لا يمكن تأكيد عطل المنفذ أو اللوحة إلا بقياس كهربائي صحيح.",
        "tags": ["charging", "port", "cable", "battery", "شحن", "منفذ", "كابل", "بطارية"],
        "refs": [
            ("iPhone Repair and Service", "Apple Support", "https://support.apple.com/iphone/repair"),
            ("Product Support", "Samsung", "https://www.samsung.com/us/support/"),
        ],
    },
    {
        "slug": "laptop-thermal-and-fan", "category": "laptop",
        "title_en": "Laptop heat, fan noise and shutdowns", "title_ar": "حرارة الحاسوب وضجيج المروحة والإيقاف المفاجئ",
        "summary_en": "How dust, blocked airflow and cooling faults cause overheating.",
        "summary_ar": "كيف يسبب الغبار وانسداد تدفق الهواء وأعطال التبريد السخونة الزائدة.",
        "body_en": "A laptop processor and graphics chip produce heat that heat pipes carry to a fan and cooling fins. Dust, a blocked vent or a worn fan reduces airflow, so the system slows down or shuts off to protect itself. Use the laptop on a hard, flat surface and keep vents clear. Fan cleaning or thermal paste replacement needs opening the chassis; let a qualified technician do it. Repeated shutdowns can also come from a battery or power fault.",
        "body_ar": "ينتج معالج الحاسوب وشريحة الرسوميات حرارة تنقلها الأنابيب الحرارية إلى المروحة وزعانف التبريد. يقلل الغبار أو انسداد الفتحات أو تآكل المروحة تدفق الهواء، فيبطئ النظام نفسه أو ينطفئ لحمايتها. استخدم الحاسوب على سطح صلب ومستوٍ وأبقِ الفتحات مفتوحة. تنظيف المروحة أو تغيير المعجون الحراري يحتاج فتح الهيكل؛ ودع فنياً مؤهلاً يقوم بذلك. قد تأتي الإيقافات المتكررة أيضاً من عطل في البطارية أو الطاقة.",
        "tags": ["laptop", "fan", "heat", "overheat", "shutdown", "cooling", "حاسوب", "مروحة", "حرارة", "سخونة", "تبريد"],
        "refs": [
            ("ENERGY STAR Computers", "U.S. Environmental Protection Agency", "https://www.energystar.gov/products/computers"),
        ],
    },
    {
        "slug": "laptop-battery-and-power", "category": "laptop",
        "title_en": "Laptop battery and power checks", "title_ar": "فحص بطارية الحاسوب والطاقة",
        "summary_en": "Battery age, charging faults and safe first checks.",
        "summary_ar": "عمر البطارية وأعطال الشحن والفحوص الأولية الآمنة.",
        "body_en": "A laptop battery loses capacity over time. Short run time is often normal aging, but swelling, a very hot pack or a burning smell is a hazard. Confirm that the charger is the correct type and check the charging indicator. Do not open a battery pack. If the laptop does not charge with a known good charger, a port, cable, battery or board fault is possible; only testing can decide which one.",
        "body_ar": "تفقد بطارية الحاسوب سعتها مع الوقت. غالباً ما يكون قصر زمن التشغيل تقادماً طبيعياً، لكن الانتفاخ أو السخونة الشديدة أو رائحة الاحتراق خطر. تأكد أن الشاحن من النوع الصحيح وافحص مؤشر الشحن. لا تفتح حزمة البطارية. إذا لم يشحن الحاسوب بشاحن جيد معروف فقد يكون العطل في المنفذ أو الكابل أو البطارية أو اللوحة؛ والاختبار وحده يحدد السبب.",
        "tags": ["laptop", "battery", "charger", "power", "not charging", "بطارية", "شاحن", "طاقة", "لا يشحن"],
        "refs": [
            ("How Lithium-ion Batteries Work", "U.S. Department of Energy", "https://www.energy.gov/energysaver/articles/how-lithium-ion-batteries-work"),
            ("ENERGY STAR Computers", "U.S. Environmental Protection Agency", "https://www.energystar.gov/products/computers"),
        ],
    },
    {
        "slug": "car-engine-cooling-system", "category": "car",
        "title_en": "How a vehicle cooling system works", "title_ar": "كيف يعمل نظام تبريد السيارة",
        "summary_en": "Coolant, radiator, thermostat and overheating warning signs.",
        "summary_ar": "سائل التبريد والرادياتير والثرموستات وعلامات السخونة الزائدة.",
        "body_en": "A liquid cooling system moves heat from the engine to the radiator. A pump circulates coolant, and a thermostat controls flow as the engine warms. Overheating can come from low coolant, a leak, a stuck thermostat, a weak pump or a blocked radiator. Never open a cooling system cap while the engine is hot: hot pressurised coolant can cause severe burns. If the temperature gauge rises or a warning appears, stop safely and arrange professional service.",
        "body_ar": "ينقل نظام التبريد السائل الحرارة من المحرك إلى الرادياتير. تدير المضخة سائل التبريد ويتحكم الثرموستات في التدفق مع سخونة المحرك. قد تأتي السخونة الزائدة من نقص السائل أو تسرب أو ثرموستات عالق أو ضعف المضخة أو انسداد الرادياتير. لا تفتح غطاء نظام التبريد أبداً والمحرك ساخن: فالسائل الساخن المضغوط قد يسبب حروقاً شديدة. إذا ارتفع مؤشر الحرارة أو ظهر تحذير فتوقف بأمان واطلب صيانة احترافية.",
        "tags": ["car", "engine", "coolant", "radiator", "overheating", "temperature", "سيارة", "محرك", "تبريد", "رادياتير", "سخونة", "حرارة"],
        "refs": [
            ("Owner's Manuals and Guides", "Toyota Owners", "https://www.toyota.com/owners/"),
            ("Owner Resources", "Honda Owners", "https://owners.honda.com/"),
        ],
    },
    {
        "slug": "car-brakes-and-steering-safety", "category": "car",
        "title_en": "Brake and steering warning signs", "title_ar": "علامات تحذير الفرامل والتوجيه",
        "summary_en": "When brake or steering symptoms need immediate professional inspection.",
        "summary_ar": "متى تحتاج أعراض الفرامل أو التوجيه إلى فحص احترافي فوري.",
        "body_en": "Brakes slow the vehicle by friction, usually with hydraulic pressure pressing pads against discs. Steering links direct the front wheels. Squealing, grinding, a soft or long brake pedal, pulling to one side, vibration, play in the steering or a steering warning light can indicate a safety fault. Brake and steering systems are hazardous. Do not dismantle or adjust them yourself. Stop driving and contact a qualified technician if braking or steering feels abnormal.",
        "body_ar": "تخفف الفرامل سرعة السيارة بالاحتكاك، غالباً بضغط هيدروليكي يضغط الوسادات على الأقراص. وروابط التوجيه توجه العجلات الأمامية. قد تشير الصرير أو الاحتكاك المعدني أو دواسة الفرامل اللينة أو الطويلة أو الانحراف لجانب أو الاهتزاز أو اللعب في المقود أو ضوء تحذير التوجيه إلى عطل في السلامة. أنظمة الفرامل والتوجيه خطرة. لا تفككها أو تعدلها بنفسك. توقف عن القيادة وتواصل مع فني مؤهل إذا شعرت بخلل في الفرملة أو التوجيه.",
        "tags": ["car", "brakes", "steering", "safety", "brake noise", "vibration", "سيارة", "فرامل", "توجيه", "سلامة", "اهتزاز"],
        "refs": [
            ("Vehicle Safety", "U.S. National Highway Traffic Safety Administration", "https://www.nhtsa.gov/vehicle-safety"),
            ("Owner's Manuals and Guides", "Toyota Owners", "https://www.toyota.com/owners/"),
        ],
    },
    {
        "slug": "refrigerator-cooling-basics", "category": "refrigerator",
        "title_en": "How a refrigerator cools", "title_ar": "كيف تعمل الثلاجة على التبريد",
        "summary_en": "Compressor, coils, fan, defrost and gasket basics.",
        "summary_ar": "أساسيات الضاغط والملفات والمروحة وإذابة الجليد والحشية.",
        "body_en": "A refrigerator moves heat from inside the cabinet to the room. The compressor circulates refrigerant through the evaporator coils inside, where it absorbs heat, and the condenser coils outside, where it releases heat. A fan circulates cold air. A heater and timer remove frost from the evaporator. Common causes of weak cooling include a dirty condenser, a worn door gasket, a blocked fan or heavy frost. Refrigerant and mains electrical parts need a licensed technician. Do not open the sealed refrigerant circuit or handle the compressor wiring yourself.",
        "body_ar": "تنقل الثلاجة الحرارة من داخل الخزانة إلى الغرفة. يدير الضاغط غاز التبريد عبر ملفات المبخر بالداخل حيث يمتص الحرارة، وملفات المكثف بالخارج حيث يطلقها. وتدير المروحة الهواء البارد. يزيل السخان والمؤقت الصقيع عن المبخر. من أسباب ضعف التبريد الشائعة اتساخ المكثف أو تآكل حشية الباب أو انسداد المروحة أو تراكم الصقيع. يحتاج غاز التبريد وأجزاء الكهرباء الرئيسية إلى فني مرخص. لا تفتح دائرة التبريد المغلقة ولا تتعامل مع أسلاك الضاغط بنفسك.",
        "tags": ["refrigerator", "fridge", "compressor", "cooling", "not cooling", "freezer", "frost", "gasket", "ثلاجة", "تبريد", "ضاغط", "لا تبرد", "صقيع", "حشية"],
        "refs": [
            ("Refrigerators", "U.S. Department of Energy - Energy Saver", "https://www.energy.gov/energysaver/refrigerators"),
            ("ENERGY STAR Refrigerators", "U.S. Environmental Protection Agency", "https://www.energystar.gov/products/refrigerators"),
            ("Section 608 Certified Refrigerant Technicians", "U.S. Environmental Protection Agency", "https://www.epa.gov/section608"),
        ],
    },
    {
        "slug": "electrical-and-battery-safety", "category": "general",
        "title_en": "Electrical and battery safety basics", "title_ar": "أساسيات السلامة الكهربائية والبطاريات",
        "summary_en": "Hazard signs that need a qualified technician, not DIY repair.",
        "summary_ar": "علامات الخطر التي تحتاج فنياً مؤهلاً لا إصلاحاً منزلياً.",
        "body_en": "Mains voltage, high-voltage battery packs, capacitors and inverter circuits can injure or kill even when a device appears switched off. Smoke, sparks, a burning smell, a swollen battery, a gas smell or a refrigerant leak are danger signs. Stop using the device, keep people away and do not open it. Qualified technicians use isolation, test instruments and protective equipment. A qualified technician can also confirm a diagnosis through reliable tests.",
        "body_ar": "قد يؤدي جهد الكهرباء الرئيسي وحزم البطاريات عالية الجهد والمكثفات ودوائر العاكس إلى إصابة أو وفاة حتى عندما يبدو الجهاز مغلقاً. الدخان والشرر ورائحة الاحتراق والبطارية المنتفخة ورائحة الغاز وتسرب غاز التبريد علامات خطر. توقف عن استخدام الجهاز وأبعد الأشخاص ولا تفتحه. يستخدم الفنّيون المؤهلون العزل وأجهزة الاختبار ومعدات الحماية. ويستطيع الفني المؤهل أيضاً تأكيد التشخيص باختبارات موثوقة.",
        "tags": ["safety", "high voltage", "battery", "smoke", "sparks", "gas", "refrigerant", "سلامة", "جهد عالٍ", "بطارية", "دخان", "شرر", "غاز"],
        "refs": [
            ("Electrical Safety", "U.S. Occupational Safety and Health Administration", "https://www.osha.gov/electrical"),
            ("Battery Safety Education", "U.S. Consumer Product Safety Commission", "https://www.cpsc.gov/Safety-Education/Safety-Education-Centers/Batteries"),
        ],
    },
    {
        "slug": "smartphone-liquid-and-charging-port", "category": "smartphone",
        "title_en": "Liquid in the phone port and corrosion", "title_ar": "السائل في منفذ الهاتف والتآكل",
        "summary_en": "Moisture alerts, safe drying steps, corrosion risk and when to get help.",
        "summary_ar": "تنبيهات الرطوبة وخطوات التجفيف الآمنة وخطر التآكل ومتى تطلب المساعدة.",
        "body_en": "Many phones show an alert when liquid is found in the charging connector or on a cable or accessory. Charging while the connector is wet can corrode the pins and cause permanent damage. Unplug all cables. Tap the phone gently with the connector facing down to remove excess liquid, then leave it in a dry area with good airflow. Apple advises waiting at least 5 hours before charging or connecting a Lightning or USB-C accessory after liquid exposure. Do not use heat, a hair dryer or compressed air, and do not insert anything into the port. Water resistance is tested under controlled conditions and decreases with normal wear. If the phone was submerged, fell into salty or sugary liquid, or shows corrosion or a repeated moisture alert, ask a qualified technician to inspect it.",
        "body_ar": "تُظهر كثير من الهواتف تنبيهاً عند وجود سائل في موصل الشحن أو على الكابل أو الملحق. الشحن والموصل مبتل قد يتسبب بتآكل الإبر وتلف دائم. افصل كل الكابلات. انفض الهاتف بلطف والموصل متجه للأسفل لإخراج السائل الزائد ثم اتركه في مكان جاف جيد التهوية. تنصح Apple بالانتظار 5 ساعات على الأقل قبل الشحن أو توصيل ملحق Lightning أو USB-C بعد التعرض للسائل. لا تستخدم الحرارة أو مجفف الشعر أو الهواء المضغوط ولا تدخل شيئاً في المنفذ. مقاومة الماء تُختبر بشروط مخبرية وتقل مع الاستخدام العادي. إذا غُمر الهاتف أو سقط في سائل مالح أو سكري أو ظهر عليه تآكل أو تنبيه رطوبة متكرر فاطلب من فني مؤهل فحصه.",
        "tags": ["liquid", "water", "moisture", "charging port", "corrosion", "charger", "سائل", "ماء", "رطوبة", "منفذ الشحن", "تآكل", "شحن"],
        "refs": [
            ("If you see a liquid-detection alert on your iPhone", "Apple Support", "https://support.apple.com/en-us/102643"),
            ("About splash, water, and dust resistance of iPhone 7 and later", "Apple Support", "https://support.apple.com/en-us/108039"),
        ],
    },
    {
        "slug": "laptop-display-flicker-and-lines", "category": "laptop",
        "title_en": "Laptop screen flicker, lines and black screen", "title_ar": "وميض شاشة الحاسوب وخطوطها والشاشة السوداء",
        "summary_en": "Common display, cable and driver causes, and safe checks before repair.",
        "summary_ar": "أسباب شائعة في الشاشة والكابل والتعريفات وفحوص آمنة قبل التصليح.",
        "body_en": "A laptop screen problem can come from the display panel, the display cable that passes through the hinge, the graphics hardware or the graphics driver. Flicker, horizontal or vertical lines, or an image that changes when the lid moves can point to a failing cable or panel connection. Software causes such as an incorrect refresh rate or an outdated graphics driver are also common. Check for physical damage, move the lid slowly back and forth while watching the screen, and connect an external monitor. If the external monitor shows a normal image while the laptop screen stays dark, the fault is in the laptop display path. Update the graphics driver and run the built-in display diagnostics. Replacing a panel or display cable needs opening the lid assembly; let a qualified technician do it.",
        "body_ar": "قد تأتي مشكلة شاشة الحاسوب من لوحة العرض أو كابل الشاشة المار عبر المفصلة أو عتاد الرسوميات أو تعريف الرسوميات. قد يشير الوميض أو الخطوط الأفقية أو العمودية أو تغير الصورة عند تحريك الغطاء إلى كابل أو وصلة شاشة ضعيفة. الأسباب البرمجية شائعة أيضاً مثل معدل تحديث غير صحيح أو تعريف رسوميات قديم. افحص وجود تلف مادي وحرّك الغطاء ببطء للأمام والخلف مع مراقبة الشاشة ووصّل شاشة خارجية. إذا أظهرت الشاشة الخارجية صورة طبيعية بينما بقيت شاشة الحاسوب سوداء فالعطل في مسار شاشة الحاسوب. حدّث تعريف الرسوميات وشغّل تشخيص الشاشة المدمج. استبدال اللوحة أو كابل الشاشة يحتاج فتح مجموعة الغطاء؛ ودع فنياً مؤهلاً يقوم بذلك.",
        "tags": ["laptop", "display", "screen", "flicker", "lines", "black screen", "hinge", "cable", "driver", "شاشة", "حاسوب", "وميض", "خطوط", "شاشة سوداء", "مفصلة", "كابل", "تعريف"],
        "refs": [
            ("How to troubleshoot display or video issues on a Dell laptop LCD panel", "Dell Support", "https://www.dell.com/support/kbdoc/en-us/000134946/how-to-troubleshoot-display-or-video-issues-on-dell-laptop-lcd-panel"),
            ("How to fix a flickering laptop screen", "Microsoft Surface", "https://www.microsoft.com/en-us/surface/do-more-with-surface/flickering-laptop-screen"),
        ],
    },
    {
        "slug": "desktop-no-power-and-psu", "category": "laptop",
        "title_en": "Desktop computer has no power: power supply and cable checks", "title_ar": "الحاسوب المكتبي لا يعمل: فحص مزود الطاقة والكابل",
        "summary_en": "Outlet, cable and power supply unit checks for a desktop that does not turn on.",
        "summary_ar": "فحوص المقبس والكابل ومزود الطاقة لحاسوب مكتبي لا يعمل.",
        "body_en": "When a desktop shows no lights, no fan movement and no image, it may not be receiving power. Start with the wall outlet: test it with another device, bypass any power strip or extension cord, and plug the power cable directly into the outlet. Check that the power supply switch on the back is set to on and that the cable is firmly connected. Some desktop power supplies have a self-test button and light; a light that stays off after removing the load points to a possible power supply fault. Mains voltage and capacitors inside the power supply can cause electric shock even when the computer is unplugged. Do not open the power supply. Ask a qualified technician to test or replace it.",
        "body_ar": "عندما لا تظهر على الحاسوب المكتبي أي أضواء ولا حركة للمروحة ولا صورة فقد لا يصل إليه التيار. ابدأ بمقبس الحائط: اختبره بجهاز آخر وتجاوز أي مشترك أو وصلة إطالة واوصل كابل الطاقة مباشرة بالمقبس. تأكد أن مفتاح مزود الطاقة الخلفي على وضع التشغيل وأن الكابل مثبت جيداً. بعض مزودات الطاقة المكتبية فيها زر ومصباح اختبار ذاتي؛ وبقاء المصباح مطفأً بعد فصل الحمل يشير إلى عطل محتمل في مزود الطاقة. جهد الكهرباء الرئيسي والمكثفات داخل مزود الطاقة قد تسبب صعقة كهربائية حتى والحاسوب مفصول. لا تفتح مزود الطاقة. اطلب من فني مؤهل اختباره أو استبداله.",
        "tags": ["computer", "desktop", "no power", "power supply", "psu", "cable", "outlet", "حاسوب", "مكتبي", "لا يعمل", "مزود الطاقة", "كابل", "مقبس"],
        "refs": [
            ("How to troubleshoot the power supply unit (PSU) of a Dell desktop computer", "Dell Support", "https://www.dell.com/support/kbdoc/en-us/000125185/how-to-troubleshoot-the-power-supply-unit-psu-of-a-dell-desktop-computer"),
            ("Why won't my computer turn on?", "Intel", "https://www.intel.com/content/www/us/en/gaming/resources/why-wont-my-computer-turn-on.html"),
        ],
    },
    {
        "slug": "car-battery-and-starting", "category": "car",
        "title_en": "Car does not start: battery and charging system signs", "title_ar": "السيارة لا تشتغل: علامات البطارية ونظام الشحن",
        "summary_en": "Weak battery signs, safe checks and when to call a technician.",
        "summary_ar": "علامات ضعف البطارية والفحوص الآمنة ومتى تتصل بفني.",
        "body_en": "A weak 12-volt battery often shows slow engine cranking, clicking sounds when starting, dim lights, dashboard warning lights or electronics that behave strangely. Batteries age and can fail suddenly, especially in hot or cold weather. Loose or corroded terminal connections can cause the same signs as a weak battery. Keep the terminal connections clean and tight, and avoid repeated long cranking. A slow crank or a battery warning light can also come from the charging system, such as the alternator. Testing with a battery and charging-system tester confirms which part is weak. Keep sparks and flames away from a battery, and do not jump-start a frozen or visibly damaged battery. Ask a technician or a roadside service to test the battery.",
        "body_ar": "غالباً ما تُظهر بطارية 12 فولت الضعيفة دوراناً بطيئاً للمحرك أو أصوات نقر عند التشغيل أو أضواء خافتة أو أضواء تحذير في لوحة القيادة أو سلوكاً غريباً للإلكترونيات. تتقادم البطاريات وقد تتعطل فجأة خصوصاً في الجو الحار أو البارد. ارتخاء أطراف التوصيل أو تآكلها قد يسبب العلامات نفسها. أبقِ الأطراف نظيفة ومشدودة وتجنب التشغيل الطويل المتكرر. الدوران البطيء أو ضوء تحذير البطارية قد يأتي أيضاً من نظام الشحن مثل المولد. الاختبار بجهاز فحص البطارية ونظام الشحن يحدد الجزء الضعيف. أبعد الشرر واللهب عن البطارية ولا تشغّل بطارية متجمدة أو متضررة ظاهرياً بوصلة خارجية. اطلب من فني أو خدمة طريق فحص البطارية.",
        "tags": ["car", "battery", "starting", "engine", "cranking", "alternator", "terminals", "سيارة", "بطارية", "تشغيل", "محرك", "شحن", "أطراف"],
        "refs": [
            ("How long do car batteries last", "AAA Automotive", "https://www.aaa.com/autorepair/articles/how-long-do-car-batteries-last"),
            ("Top signs your battery is dying", "Nissan USA Service & Maintenance", "https://www.nissanusa.com/parts-service/en/service-maintenance/batteries"),
        ],
    },
    {
        "slug": "refrigerator-leaks-frost-and-noise", "category": "refrigerator",
        "title_en": "Refrigerator water leaks, frost and unusual noises", "title_ar": "تسرب الماء والصقيع والأصوات الغريبة في الثلاجة",
        "summary_en": "Door seals, drain tray, humidity and normal compressor sounds.",
        "summary_ar": "حواشي الباب وصينية التصريف والرطوبة وأصوات الضاغط الطبيعية.",
        "body_en": "Water at the bottom of a refrigerator compartment often comes from a door that does not close fully, warm air entering the cabinet, a blocked or frozen defrost drain, an overflowing drain tray, or an appliance that is not level. Frost forms when warm moist air enters and freezes, so check that doors close fully, door seals are clean and intact, and nothing blocks the door. Test a seal by closing the door on a sheet of paper; if the paper slides out easily, the seal may be loose. Many refrigerator sounds are normal, such as coolant moving, plastic parts expanding and contracting, the compressor running or ice dropping. When a water line is connected, buzzing or knocking at the back can come from water pressure. Unplug the refrigerator before touching the drain tray. Internal panels, the ice maker and the sealed refrigerant system need a qualified technician.",
        "body_ar": "الماء في أسفل حجرة الثلاجة غالباً ما يأتي من باب لا يُغلق كاملاً أو دخول هواء دافئ إلى الخزانة أو انسداد أو تجمد مصرف إذابة الجليد أو طفح صينية التصريف أو عدم استواء الجهاز. يتكون الصقيع عند دخول هواء دافئ رطب وتجمده، لذا تأكد من إغلاق الأبواب كاملاً ونظافة حواشي الباب وسلامتها وعدم وجود شيء يعيق الباب. اختبر الحشية بإغلاق الباب على ورقة؛ إذا انزلقت الورقة بسهولة فقد تكون الحشية مرتخية. كثير من أصوات الثلاجة طبيعية مثل حركة سائل التبريد وتمدد الأجزاء البلاستيكية وانكماشها وعمل الضاغط وسقوط الثلج. عند توصيل خط الماء قد يأتي الأزيز أو الطرق في الخلف من ضغط الماء. افصل الثلاجة قبل لمس صينية التصريف. الألواح الداخلية وصانعة الثلج ودائرة التبريد المغلقة تحتاج فنياً مؤهلاً.",
        "tags": ["refrigerator", "fridge", "leak", "water", "frost", "ice", "noise", "gasket", "drain", "ثلاجة", "تسرب", "ماء", "صقيع", "جليد", "صوت", "حشية", "تصريف"],
        "refs": [
            ("Water leaks in a Samsung refrigerator", "Samsung Support", "https://www.samsung.com/us/support/troubleshoot/TSG10003766"),
            ("Frost forms in the Samsung freezer, refrigerator, or ice bucket", "Samsung Support", "https://www.samsung.com/us/support/troubleshoot/TSG10007222"),
            ("Understanding the different noises coming from your Samsung refrigerator", "Samsung Support", "https://www.samsung.com/us/support/troubleshoot/TSG10007113"),
        ],
    },
]


APP_ARTICLES = [
    {
        "slug": "smart-fix-3d-app-guide", "category": "app",
        "title_en": "SMART FIX 3D: complete app guide", "title_ar": "SMART FIX 3D: الدليل الكامل للتطبيق",
        "summary_en": "All pages, features, free access, privacy and how to report a problem.",
        "summary_ar": "كل الصفحات والميزات والوصول المجاني والخصوصية وطريقة الإبلاغ عن مشكلة.",
        "body_en": (
            "SMART FIX 3D is an educational diagnostic platform with an interactive 3D laboratory, available in English and Arabic. "
            "Pages: Home (dashboard), Diagnose, 3D Laboratory, Device Library, Knowledge Center, Diagnostic History, AI Assistant, Profile, Settings and Report a Problem. "
            "Diagnose: pick a supported model, describe the problem, choose symptoms, answer questions and add up to 4 photos (5 MB each). The AI returns possible causes, confidence (0-1), affected components, safe actions, follow-up questions and a safety level. A diagnosis is never physically tested by the app. "
            "3D Laboratory: Normal, Exploded, Cutaway, X-Ray, Internal and Isolate modes. Drag to rotate, wheel or pinch to zoom, pan, reset camera and go fullscreen. Click a part to see its details. The 3D models are representative educational models, not manufacturer CAD. "
            "History: view saved reports, add up to 4 3D screenshots, export PDF in English or Arabic, share a read-only link and revoke it. "
            "Access: SMART FIX 3D is free. Every page and tool is available to every account with no trial, subscription, card or payment. "
            "Report a Problem: open it from the sidebar, choose Bug, Suggestion or Other, write a title and description, and the current page is attached automatically. You can follow your reports and their status: Open, In review, Resolved, Closed. "
            "Privacy: uploaded photos are private and AI chat is not saved to history."
        ),
        "body_ar": (
            "SMART FIX 3D منصة تشخيص تعليمية بمختبر ثلاثي أبعاد تفاعلي، متاحة بالإنجليزية والعربية. "
            "الصفحات: الرئيسية، تشخيص، المختبر ثلاثي الأبعاد، مكتبة الأجهزة، مركز المعرفة، سجل التشخيص، الالمساعد الذكي، الملف الشخصي، الإعدادات، وإبلاغ عن مشكلة. "
            "التشخيص: اختر طرازاً مدعوماً وصف المشكلة واختر الأعراض وأجب عن الأسئلة وأضف حتى 4 صور (5 ميغابايت لكل صورة). يرجع الذكاء الاصطناعي الأسباب المحتملة ونسبة الثقة (0-1) والمكونات المتأثرة والخطوات الآمنة وأسئلة المتابعة ومستوى السلامة. لا يفحص التطبيق الجهاز فعلياً. "
            "المختبر ثلاثي الأبعاد: أوضاع عادي، مفكك، مقطوع، أشعة سينية، داخلي، وعزل. اسحب للتدوير وعجلة الفأرة أو اللمس للتقريب والتحريك وإعادة ضبط الكاميرا وملء الشاشة. انقر على جزء لرؤية تفاصيله. النماذج ثلاثية الأبعاد تمثيلية تعليمية وليست رسومات الشركة المصنعة. "
            "السجل: اعرض التقارير المحفوظة وأضف حتى 4 لقطات ثلاثية الأبعاد وصدّر PDF بالعربية أو الإنجليزية وأنشئ رابط مشاركة للقراءة فقط أو ألغه. "
            "الوصول: SMART FIX 3D مجاني. كل الصفحات والأدوات متاحة لكل حساب بلا تجربة ولا اشتراك ولا بطاقة ولا دفع. "
            "إبلاغ عن مشكلة: افتحه من القائمة الجانبية واختر خطأ أو اقتراح أو أخرى واكتب العنوان والوصف ويُرفق اسم الصفحة الحالية تلقائياً. تتابع بلاغاتك وحالتها: مفتوح، قيد المراجعة، تم الحل، مغلق. "
            "الخصوصية: الصور المرفوعة خاصة والمحادثة لا تُحفظ في السجل."
        ),
        "tags": ["app", "guide", "help", "report", "bug", "3d", "التطبيق", "دليل", "مساعدة", "بلاغ", "مشكلة"],
        "refs": [],
    },
    {
        "slug": "smart-fix-3d-3d-lab-guide", "category": "app",
        "title_en": "Using the 3D Laboratory and diagnostic report", "title_ar": "استخدام المختبر ثلاثي الأبعاد وتقرير التشخيص",
        "summary_en": "View modes, component inspection, screenshots, PDF export and sharing.",
        "summary_ar": "أوضاع العرض وفحص المكونات واللقطات وتصدير PDF والمشاركة.",
        "body_en": (
            "Open the 3D Laboratory from the sidebar, or directly from a diagnostic report to highlight suspected components. "
            "Six view modes are available: Normal, Exploded (parts separate from the device), Cutaway, X-Ray, Internal and Isolate (shows one selected component). "
            "Rotate by dragging, zoom with the mouse wheel or pinch, pan with right drag, and use the camera presets, reset and fullscreen buttons. "
            "Click any component in the 3D view or the component list to see its name, function, specifications and related parts. "
            "Diagnostic reports in History can hold up to 4 3D screenshots, can be exported as a PDF in English or Arabic, and can be shared with a read-only link that you can revoke at any time. "
            "All 3D models are original representative educational models, not manufacturer CAD; the internal layout may differ from a real device."
        ),
        "body_ar": (
            "افتح المختبر ثلاثي الأبعاد من القائمة الجانبية أو مباشرة من تقرير تشخيص لإبراز المكونات المشتبه بها. "
            "تتوفر ستة أوضاع عرض: عادي، مفكك (تنفصل الأجزاء عن الجهاز)، مقطوع، أشعة سينية، داخلي، وعزل (يعرض مكوناً واحداً محدداً). "
            "دوّر بالسحب وقرّب بعجلة الفأرة أو باللمس وحرّك بالسحب الأيمن واستخدم إعدادات الكاميرا وإعادة الضبط وملء الشاشة. "
            "انقر على أي مكون في العرض أو القائمة لرؤية اسمه ووظيفته ومواصفاته والأجزاء المرتبطة به. "
            "يمكن لتقارير التشخيص في السجل حفظ حتى 4 لقطات ثلاثية الأبعاد وتصديرها PDF بالعربية أو الإنجليزية ومشاركتها برابط للقراءة فقط يمكنك إلغاؤه في أي وقت. "
            "جميع النماذج ثلاثية الأبعاد تمثيلية تعليمية أصلية وليست رسومات الشركة المصنعة وقد يختلف الترتيب الداخلي عن الجهاز الحقيقي."
        ),
        "tags": ["app", "3d", "lab", "exploded", "xray", "cutaway", "screenshot", "pdf", "share", "المختبر", "مفكك", "أشعة", "لقطة", "مشاركة"],
        "refs": [],
    },
]


def seed_knowledge(db: Session) -> None:
    for item in ARTICLES + APP_ARTICLES:
        existing = db.query(KnowledgeArticle).filter(KnowledgeArticle.slug == item["slug"]).first()
        if existing:
            if item["slug"] == "smart-fix-3d-app-guide":
                for field in ("title_en", "title_ar", "summary_en", "summary_ar", "body_en", "body_ar", "tags"):
                    setattr(existing, field, item[field])
            continue
        article = KnowledgeArticle(**{k: v for k, v in item.items() if k not in ("refs",)})
        db.add(article)
        db.flush()
        for title, publisher, url in item["refs"]:
            db.add(KnowledgeReference(article_id=article.id, title=title, publisher=publisher, url=url, accessed_at=ACCESSED))
