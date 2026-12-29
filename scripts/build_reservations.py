# -*- coding: utf-8 -*-
"""Build the six static reservation pages. Usage: python3 scripts/build_reservations.py OUTPUT_ROOT."""
from pathlib import Path
from lounge_pages import MENUS
from urllib.parse import quote
import json, html, hashlib, base64, re, sys
from business_entity import ADDRESS, MAPS_PROFILE, WALKING_DIRECTIONS, apply_restaurant_location
ROOT = Path(sys.argv[1])
BASE = 'https://www.pusulalounge.com'
LANGS = {'tr':('Türkçe','/rezervasyon/','tr_TR'), 'en':('English','/en/reservation/','en_GB'), 'ru':('Русский','/ru/reservation/','ru_RU'), 'ko':('한국어','/ko/reservation/','ko_KR'), 'ar':('العربية','/ar/reservation/','ar_AR'), 'zh':('中文','/zh/reservation/','zh_CN')}
# Copy is rendered into HTML; no client-side translation or language redirects are required.
COPY = {
 'tr': dict(title='Taksim’de Masa Rezervasyonu · Pusula Lounge, Beyoğlu', description='Taksim, Beyoğlu’nda kahvaltı, akşam yemeği veya waffle için Pusula Lounge’a masa talebi gönderin. Tarih, saat ve kişi sayısını seçip WhatsApp’ta teyitleşin.', heading='Taksim’de masa rezervasyonu', lead='Kahvaltı, akşam yemeği, waffle veya kahve molası için ziyaret saatinizi seçin; masa talebinizi WhatsApp’ta paylaşın.', home='Ana sayfa', menu='Menü ve fiyatlar', location='Yol tarifi', languages='Dil seçimi', reservation='Rezervasyon', skip='Rezervasyon formuna geç', visit='Ne zaman geliyorsunuz?', contact='Sizi tanıyalım', date='Tarih', time='Saat', guests='Kişi sayısı', name='Adınız soyadınız', phone='Telefon (ülke koduyla)', note='Bir notunuz var mı? (isteğe bağlı)', placeholder='Akşam yemeği, waffle, çocuk sandalyesi, özel gün veya başka bir not…', submit='WhatsApp ile rezervasyon iste', confirm='WhatsApp’ta Gönder’e dokunun. Masanız, ekibimizin onayından sonra ayrılır.', zone='Tüm saatler İstanbul saatidir.', breakfast='Kahvaltı · Her gün 08:00–17:00', photo='Pusula’da, aynı sofra etrafında.', alt='Pusula Lounge’da kırmızı kareli masa örtüsü üzerinde Van kahvaltısı', visitTitle='İstiklal’de buluşalım.', visitText='Pusula Lounge, İstanbul Beyoğlu’nda, İstiklal çevresinde; adresimiz Sinek Çıkmazı No:3. Serpme Van kahvaltısı, menemen, pişi ve gözleme seçeneklerini menüde inceleyebilirsiniz.', faqTitle='Gelmeden önce', questions=[['Rezervasyonum ne zaman kesinleşir?', 'Form, bilgilerinizi içeren bir WhatsApp mesajı hazırlar. WhatsApp’ta mesajı gönderin; masa uygunluğunu ekibimiz teyit ettiğinde rezervasyonunuz kesinleşir.'], ['Kahvaltı hangi saatlerde servis ediliyor?', 'Kahvaltı servisi her gün 08:00–17:00 arasındadır. Özel gün saatlerini ve seçtiğiniz saat için masa uygunluğunu ekibimize sorun.'], ['Grup veya özel talep için ne yapmalıyım?', 'Kişi sayısını seçin; çocuk sandalyesi, alerji veya diğer ihtiyaçlarınızı not alanına ekleyin. Taleplerin karşılanabildiğini ekibimizden teyit edin.']], ready='Talebiniz hazır.', readyText='WhatsApp açıldığında mesajı gönderin ve ekibimizin onayını bekleyin. Açılmadıysa aşağıdaki bağlantıyı kullanın.', open='WhatsApp’ı aç', edit='Bilgileri düzenle', copy='Mesajı kopyala', sms='SMS ile paylaş', call='Telefonla ulaşın', message='Rezervasyon mesajınız', copied='Mesaj kopyalandı.', copyFallback='Metin seçildi; cihazınızın Kopyala seçeneğini kullanın.', required='Bu alanı doldurun.', dateError='Bugünü veya ileri bir tarihi seçin.', timeError='İstanbul saatine göre ileri bir saat seçin.', guestsError='1–999 arasında tam sayı yazın.', nameError='Lütfen en az iki karakterle adınızı yazın.', phoneError='Ülke koduyla birlikte geçerli bir telefon numarası yazın.', intro='Merhaba, Pusula Lounge için rezervasyon talebim var.', outro='Masa uygunluğunu ve rezervasyonumu teyit edebilir misiniz?', less='Bir kişi azalt', more='Bir kişi ekle'),
 'en': dict(title='Table Reservations in Taksim · Pusula Lounge, Istanbul', description='Request a table at Pusula Lounge in Taksim, Istanbul, for breakfast, dinner or a waffle and coffee break. Choose your date, time and guests, then confirm on WhatsApp.', heading='Request a table in Taksim', lead='Join us for breakfast, dinner, waffles or coffee near İstiklal. Choose your visit and send a table request on WhatsApp.', home='Home', menu='Menu & prices', location='Directions', languages='Choose language', reservation='Reservations', skip='Skip to reservation form', visit='When are you joining us?', contact='Your contact details', date='Date', time='Time', guests='Guests', name='Full name', phone='Phone with country code', note='Anything to add? (optional)', placeholder='Dinner, waffles, a high chair, a special occasion or another note…', submit='Request a table on WhatsApp', confirm='Tap Send in WhatsApp. Your table is reserved after our team confirms.', zone='All times are Istanbul time.', breakfast='Breakfast · Daily 08:00–17:00', photo='Around the table at Pusula.', alt='Van breakfast on a red checked tablecloth at Pusula Lounge', visitTitle='Meet us near İstiklal.', visitText='Pusula Lounge is at Sinek Çıkmazı No:3 in Beyoğlu, Istanbul, in the İstiklal area of Taksim. Browse our menu for shared Van breakfast, menemen, pişi and gözleme.', faqTitle='Before you come', questions=[['When is my reservation confirmed?', 'The form prepares a WhatsApp message with your details. Send it in WhatsApp; your reservation is confirmed when our team confirms table availability.'], ['What are the breakfast hours?', 'Breakfast is served daily from 08:00 to 17:00. Ask our team about special-day hours and table availability at your preferred time.'], ['How do I request a group table or special arrangements?', 'Enter your guest count and add high-chair requests, allergies or other needs in the note. Please confirm with our team that we can accommodate them.']], ready='Your request is ready.', readyText='Send the message in WhatsApp and wait for our team to confirm. If WhatsApp did not open, use the link below.', open='Open WhatsApp', edit='Edit details', copy='Copy message', sms='Share by SMS', call='Call us', message='Your reservation message', copied='Message copied.', copyFallback='Text selected. Use your device’s Copy command.', required='Please fill in this field.', dateError='Choose today or a future date.', timeError='Choose a future time in Istanbul.', guestsError='Enter a whole number from 1 to 999.', nameError='Enter your name using at least two characters.', phoneError='Enter a valid phone number with country code.', intro='Hello, I would like to request a table at Pusula Lounge.', outro='Could you confirm table availability and my reservation?', less='Remove one guest', more='Add one guest'),
 'ru': dict(title='Бронь завтрака в Таксиме, Стамбул · Pusula Lounge', description='Забронируйте столик на ванский завтрак в Pusula Lounge рядом с Истикляль, Бейоглу, Стамбул. Выберите дату, время и число гостей и напишите нам в WhatsApp.', heading='Бронь завтрака в Таксиме', lead='Ванский завтрак рядом с Истикляль, в Таксиме. Выберите дату и отправьте нам запрос на столик в WhatsApp.', home='Главная', menu='Меню и цены', location='Как добраться', languages='Выбрать язык', reservation='Бронирование', skip='Перейти к форме бронирования', visit='Когда вас ждать?', contact='Ваши контакты', date='Дата', time='Время', guests='Число гостей', name='Имя и фамилия', phone='Телефон с кодом страны', note='Пожелания (необязательно)', placeholder='Детский стульчик, особый повод, питание…', submit='Запросить столик в WhatsApp', confirm='Нажмите «Отправить» в WhatsApp. Столик забронирован после подтверждения нашей командой.', zone='Всё время указано по Стамбулу.', breakfast='Завтрак · Ежедневно 08:00–17:00', photo='За общим столом в Pusula.', alt='Ванский завтрак на красной клетчатой скатерти в Pusula Lounge', visitTitle='Встретимся у Истикляль.', visitText='Pusula Lounge находится по адресу Sinek Çıkmazı No:3 в Бейоглу, Стамбул, рядом с Истикляль в районе Таксим. В меню — ванский завтрак на компанию, менемен, пиши и гёзлеме.', faqTitle='Перед визитом', questions=[['Когда подтверждается бронирование?', 'Форма готовит сообщение WhatsApp с вашими данными. Отправьте его в WhatsApp. Бронирование подтверждено, когда наша команда подтвердит наличие столика.'], ['Когда подают завтрак?', 'Завтрак подают ежедневно с 08:00 до 17:00. Уточните у команды часы в праздничные дни и наличие столика в нужное время.'], ['Как забронировать для группы или передать пожелания?', 'Укажите число гостей и добавьте в примечании запрос на детский стульчик, сведения об аллергии или другие пожелания. Уточните у команды возможность их выполнения.']], ready='Ваш запрос готов.', readyText='Отправьте сообщение в WhatsApp и дождитесь подтверждения команды. Если WhatsApp не открылся, нажмите на ссылку ниже.', open='Открыть WhatsApp', edit='Изменить данные', copy='Копировать сообщение', sms='Отправить по SMS', call='Позвонить нам', message='Ваше сообщение', copied='Сообщение скопировано.', copyFallback='Текст выделен. Используйте команду «Копировать».', required='Заполните это поле.', dateError='Выберите сегодняшнюю или будущую дату.', timeError='Выберите будущее время по Стамбулу.', guestsError='Введите целое число от 1 до 999.', nameError='Введите имя: не менее двух символов.', phoneError='Введите действительный телефон с кодом страны.', intro='Здравствуйте! Хочу забронировать столик в Pusula Lounge.', outro='Пожалуйста, подтвердите наличие столика и бронирование.', less='Уменьшить число гостей', more='Добавить гостя'),
 'ko': dict(title='이스탄불 탁심 아침 식사 예약 · Pusula Lounge', description='이스탄불 탁심 이스티클랄 인근 Pusula Lounge에서 반 지역식 아침 식사를 예약하세요. 날짜, 시간, 인원을 선택하고 WhatsApp으로 매장에 요청을 보내세요.', heading='탁심 아침 식사 예약', lead='탁심 이스티클랄 인근에서 즐기는 반 지역식 아침 식사. 방문 일정을 선택하고 WhatsApp으로 예약을 요청하세요.', home='홈', menu='메뉴 및 가격', location='오시는 길', languages='언어 선택', reservation='예약', skip='예약 양식으로 이동', visit='언제 방문하시나요?', contact='연락처', date='날짜', time='시간', guests='인원', name='성명', phone='전화번호 (국가번호 포함)', note='요청 사항 (선택)', placeholder='유아용 의자, 기념일, 식이 요구 사항…', submit='WhatsApp으로 예약 요청', confirm='WhatsApp에서 보내기를 눌러 주세요. 매장에서 확인한 후 예약이 확정됩니다.', zone='모든 시간은 이스탄불 현지 시간입니다.', breakfast='아침 식사 · 매일 08:00–17:00', photo='Pusula에서 함께하는 식탁.', alt='Pusula Lounge의 빨간 체크 식탁보 위에 차려진 반 지역식 아침 식사', visitTitle='이스티클랄 근처에서 만나요.', visitText='Pusula Lounge는 이스탄불 베이올루 탁심의 이스티클랄 인근 Sinek Çıkmazı No:3에 있습니다. 나눠 먹는 반 지역식 아침 식사와 메네멘, 피시, 괴즐레메를 메뉴에서 확인하세요.', faqTitle='방문 전 확인해 주세요', questions=[['예약은 언제 확정되나요?', '양식을 작성하면 입력하신 정보로 WhatsApp 메시지가 준비됩니다. WhatsApp에서 메시지를 보내고 매장으로부터 테이블 이용 가능 여부를 확인받으면 예약이 확정됩니다.'], ['아침 식사는 몇 시에 제공되나요?', '매일 08:00부터 17:00까지 제공합니다. 특별한 날의 운영 시간과 원하는 시간의 테이블 이용 가능 여부는 매장에 확인해 주세요.'], ['단체 예약이나 특별 요청은 어떻게 하나요?', '인원을 입력하고 유아용 의자, 알레르기 등 필요한 사항을 메모에 적어 주세요. 요청 사항 수용 여부는 매장에 확인해 주세요.']], ready='예약 요청이 준비되었습니다.', readyText='WhatsApp에서 메시지를 보내고 매장의 확인을 기다려 주세요. WhatsApp이 열리지 않았다면 아래 링크를 눌러 주세요.', open='WhatsApp 열기', edit='정보 수정', copy='메시지 복사', sms='SMS로 공유', call='전화 문의', message='예약 메시지', copied='메시지를 복사했습니다.', copyFallback='텍스트가 선택되었습니다. 기기의 복사 기능을 사용하세요.', required='이 항목을 입력해 주세요.', dateError='오늘 또는 이후 날짜를 선택해 주세요.', timeError='이스탄불 현지 시간 기준으로 이후 시간을 선택해 주세요.', guestsError='1~999 사이의 정수를 입력해 주세요.', nameError='성명을 두 글자 이상 입력해 주세요.', phoneError='국가번호를 포함한 올바른 전화번호를 입력해 주세요.', intro='안녕하세요. Pusula Lounge 테이블 예약을 요청합니다.', outro='테이블 이용 가능 여부와 예약을 확인해 주시겠어요?', less='인원 한 명 줄이기', more='인원 한 명 추가'),
 'ar': dict(title='حجز فطور في تقسيم، إسطنبول · Pusula Lounge', description='اطلب طاولة لفطور فان في Pusula Lounge قرب شارع الاستقلال في بيوغلو، إسطنبول. اختر التاريخ والوقت وعدد الضيوف وأرسل طلبك عبر واتساب.', heading='حجز فطور في تقسيم', lead='فطور فان قرب شارع الاستقلال في تقسيم. اختر موعد زيارتك وشاركنا طلب حجز الطاولة عبر واتساب.', home='الرئيسية', menu='القائمة والأسعار', location='الاتجاهات', languages='اختيار اللغة', reservation='الحجز', skip='انتقل إلى نموذج الحجز', visit='متى ننتظركم؟', contact='بيانات التواصل', date='التاريخ', time='الوقت', guests='عدد الضيوف', name='الاسم الكامل', phone='الهاتف مع رمز الدولة', note='هل لديك ملاحظة؟ (اختياري)', placeholder='كرسي أطفال، مناسبة خاصة، احتياجات غذائية…', submit='طلب طاولة عبر واتساب', confirm='اضغط «إرسال» في واتساب. يتم حجز الطاولة بعد تأكيد فريقنا.', zone='جميع الأوقات بتوقيت إسطنبول.', breakfast='الفطور · يومياً 08:00–17:00', photo='حول المائدة في Pusula.', alt='فطور فان على مفرش أحمر مربّع في Pusula Lounge', visitTitle='نلتقي قرب الاستقلال.', visitText='يقع Pusula Lounge في Sinek Çıkmazı No:3 في بيوغلو، إسطنبول، قرب شارع الاستقلال في تقسيم. تصفح القائمة للاطلاع على فطور فان للمشاركة والمنيمن والبيشي والغوزلمة.', faqTitle='قبل زيارتك', questions=[['متى يتأكد حجزي؟', 'يجهز النموذج رسالة واتساب تتضمن بياناتك. أرسلها في واتساب؛ يتأكد الحجز عندما يؤكد فريقنا توفر الطاولة.'], ['ما هي ساعات تقديم الفطور؟', 'يُقدم الفطور يومياً من 08:00 إلى 17:00. اسأل فريقنا عن مواعيد المناسبات الخاصة وتوفر الطاولة في الوقت الذي تفضله.'], ['كيف أطلب طاولة لمجموعة أو ترتيبات خاصة؟', 'أدخل عدد الضيوف وأضف طلب كرسي أطفال أو معلومات الحساسية أو الاحتياجات الأخرى في الملاحظة. يرجى تأكيد إمكانية تلبية الطلبات مع فريقنا.']], ready='طلبك جاهز.', readyText='أرسل الرسالة في واتساب وانتظر تأكيد فريقنا. إذا لم يفتح واتساب، استخدم الرابط أدناه.', open='فتح واتساب', edit='تعديل البيانات', copy='نسخ الرسالة', sms='مشاركة عبر SMS', call='اتصل بنا', message='رسالة الحجز', copied='تم نسخ الرسالة.', copyFallback='تم تحديد النص. استخدم خيار النسخ في جهازك.', required='يرجى ملء هذا الحقل.', dateError='اختر تاريخ اليوم أو تاريخاً لاحقاً.', timeError='اختر وقتاً لاحقاً بتوقيت إسطنبول.', guestsError='أدخل عدداً صحيحاً من 1 إلى 999.', nameError='أدخل اسمك بحرفين على الأقل.', phoneError='أدخل رقم هاتف صحيحاً مع رمز الدولة.', intro='مرحباً، أود طلب حجز طاولة في Pusula Lounge.', outro='هل يمكنكم تأكيد توفر الطاولة وحجزي؟', less='تقليل ضيف واحد', more='إضافة ضيف'),
 'zh': dict(title='伊斯坦布尔塔克西姆早餐订位 · Pusula Lounge', description='在伊斯坦布尔贝伊奥卢独立大街附近的 Pusula Lounge 预订凡城早餐。选择日期、时间和人数，通过 WhatsApp 与店方确认餐桌。', heading='塔克西姆早餐订位', lead='在塔克西姆独立大街附近享用凡城早餐。选择到访时间，通过 WhatsApp 向我们发送订位请求。', home='首页', menu='菜单和价格', location='路线', languages='选择语言', reservation='订位', skip='跳至订位表单', visit='您何时到访？', contact='联系方式', date='日期', time='时间', guests='人数', name='姓名', phone='电话号码（含国家代码）', note='有什么需要补充？（选填）', placeholder='儿童座椅、特殊纪念日、饮食需求…', submit='通过 WhatsApp 请求订位', confirm='请在 WhatsApp 中点击发送。店方确认后，订位才算完成。', zone='所有时间均为伊斯坦布尔当地时间。', breakfast='早餐 · 每天 08:00–17:00', photo='在 Pusula，围桌而坐。', alt='Pusula Lounge 红色格子桌布上的凡城早餐', visitTitle='在独立大街附近见。', visitText='Pusula Lounge 位于伊斯坦布尔贝伊奥卢塔克西姆独立大街附近，地址为 Sinek Çıkmazı No:3。菜单提供共享凡城早餐、土耳其炒蛋 menemen、炸面包 pişi 和馅饼 gözleme。', faqTitle='到访前须知', questions=[['订位何时确认？', '表单会根据您的信息准备一条 WhatsApp 消息。请在 WhatsApp 中发送，店方确认有座位后，订位才算完成。'], ['早餐供应时间是几点？', '每天 08:00 至 17:00 供应早餐。特殊日期的营业时间及所选时间是否有座位，请向店方确认。'], ['团体订位或特殊需求如何提出？', '输入人数，并在备注中说明儿童座椅、过敏或其他需求。请与店方确认能否安排。']], ready='订位请求已准备好。', readyText='请在 WhatsApp 中发送消息，并等待店方确认。如果 WhatsApp 未打开，请使用下方链接。', open='打开 WhatsApp', edit='修改信息', copy='复制消息', sms='通过短信分享', call='电话联系我们', message='您的订位消息', copied='消息已复制。', copyFallback='文本已选中，请使用设备的复制功能。', required='请填写此项。', dateError='请选择今天或以后的日期。', timeError='请选择伊斯坦布尔当地时间之后的时间。', guestsError='请输入 1 至 999 之间的整数。', nameError='请输入至少两个字符的姓名。', phoneError='请输入包含国家代码的有效电话号码。', intro='您好，我想在 Pusula Lounge 预订餐桌。', outro='请问能否确认有座位并确认我的订位？', less='减少一位', more='增加一位')
}
# Keep arrival intent explicit in each language so campaign and homepage links
# can preselect the visit type without changing what is stored or tracked.
VISIT_COPY = {
 'tr': {'visitTypeLabel':'Ziyaretinizin nedeni (isteğe bağlı)', 'visitTypePrompt':'Bir seçenek belirleyin', 'visitTypeMessage':'Ziyaret nedeni', 'visitTypes':{'breakfast':'Kahvaltı','dinner':'Akşam yemeği','waffle':'Waffle ve tatlı','coffee':'Çay veya kahve','other':'Diğer'}},
 'en': {'visitTypeLabel':'What brings you in? (optional)', 'visitTypePrompt':'Choose an option', 'visitTypeMessage':'Visit type', 'visitTypes':{'breakfast':'Breakfast','dinner':'Dinner','waffle':'Waffles and dessert','coffee':'Tea or coffee','other':'Other'}},
 'ru': {'visitTypeLabel':'Цель визита (необязательно)', 'visitTypePrompt':'Выберите вариант', 'visitTypeMessage':'Цель визита', 'visitTypes':{'breakfast':'Завтрак','dinner':'Ужин','waffle':'Вафли и десерт','coffee':'Чай или кофе','other':'Другое'}},
 'ko': {'visitTypeLabel':'방문 목적 (선택)', 'visitTypePrompt':'항목을 선택하세요', 'visitTypeMessage':'방문 목적', 'visitTypes':{'breakfast':'아침 식사','dinner':'저녁 식사','waffle':'와플과 디저트','coffee':'차 또는 커피','other':'기타'}},
 'ar': {'visitTypeLabel':'سبب الزيارة (اختياري)', 'visitTypePrompt':'اختر خياراً', 'visitTypeMessage':'سبب الزيارة', 'visitTypes':{'breakfast':'الفطور','dinner':'العشاء','waffle':'الوافل والحلوى','coffee':'الشاي أو القهوة','other':'أخرى'}},
 'zh': {'visitTypeLabel':'到访目的（选填）', 'visitTypePrompt':'请选择', 'visitTypeMessage':'到访目的', 'visitTypes':{'breakfast':'早餐','dinner':'晚餐','waffle':'华夫饼和甜点','coffee':'茶或咖啡','other':'其他'}},
}
DISCOVERY_COPY = {
 'ru': {'title':'Бронь столика в Таксиме · Pusula Lounge', 'description':'Запросите столик на завтрак, ужин, вафли или кофе в Pusula Lounge рядом с Истикляль, Бейоглу. Выберите дату, время и число гостей; подтвердите наличие мест в WhatsApp.', 'heading':'Запросить столик в Таксиме', 'lead':'Ванский завтрак, ужин, вафли и кофе у Истикляль. Укажите время визита и отправьте запрос команде в WhatsApp.', 'placeholder':'Ужин, вафли, детский стульчик, особый повод или другое пожелание…'},
 'ko': {'title':'이스탄불 탁심 테이블 예약 · Pusula Lounge', 'description':'이스티클랄 인근 Pusula Lounge에서 아침 식사, 저녁 식사, 와플 또는 커피를 위한 테이블을 요청하세요. 날짜, 시간, 인원을 선택하고 WhatsApp으로 확인하세요.', 'heading':'탁심 테이블 예약 요청', 'lead':'이스티클랄 근처에서 반 지역식 아침 식사, 저녁 식사, 와플과 커피를 즐겨 보세요. 방문 시간을 선택하고 WhatsApp으로 요청하세요.', 'placeholder':'저녁 식사, 와플, 유아용 의자, 기념일 또는 기타 요청…'},
 'ar': {'title':'طلب طاولة في تقسيم · Pusula Lounge', 'description':'اطلب طاولة للفطور أو العشاء أو الوافل والقهوة في Pusula Lounge قرب الاستقلال، بيوغلو. اختر التاريخ والوقت وعدد الضيوف وأكد التوفر عبر واتساب.', 'heading':'طلب طاولة في تقسيم', 'lead':'فطور فان أو عشاء أو وافل وقهوة قرب شارع الاستقلال. اختر موعد زيارتك وأرسل طلب الطاولة عبر واتساب.', 'placeholder':'العشاء، الوافل، كرسي أطفال، مناسبة خاصة أو طلب آخر…'},
 'zh': {'title':'伊斯坦布尔塔克西姆餐桌预约 · Pusula Lounge', 'description':'在贝伊奥卢独立大街附近的 Pusula Lounge，为早餐、晚餐、华夫饼或咖啡时光预约餐桌。选择日期、时间和人数，并通过 WhatsApp 确认。', 'heading':'塔克西姆餐桌预约请求', 'lead':'在独立大街附近享用凡城早餐、晚餐、华夫饼或咖啡。选择到访时间，通过 WhatsApp 向我们发送请求。', 'placeholder':'晚餐、华夫饼、儿童座椅、纪念日或其他需求…'},
}
for language, additions in VISIT_COPY.items():
    COPY[language].update(additions)
for language, additions in DISCOVERY_COPY.items():
    COPY[language].update(additions)
VISIT_INFO_COPY = {
 'tr':'Kahvaltı menüsünde Van kahvaltısı, menemen, pişi ve gözleme seçeneklerini inceleyin. Akşam yemeği, waffle, tatlı, çay ve kahvenin o günkü seçenekleri ile fiyatlarını ekibimize sorun.',
 'en':'Browse the menu for Van breakfast, menemen, pişi and gözleme. Ask our team which dinner, waffle, dessert, tea and coffee options are available and what they cost on the day of your visit.',
 'ru':'В меню можно посмотреть ванский завтрак, менемен, пиши и гёзлеме. Уточните у команды, какие блюда на ужин, вафли, десерты, чай и кофе доступны в день визита и сколько они стоят.',
 'ko':'메뉴에서 반 지역식 아침 식사, 메네멘, 피시, 괴즐레메를 확인하세요. 저녁 식사, 와플, 디저트, 차와 커피의 당일 제공 여부와 가격은 매장에 문의해 주세요.',
 'ar':'تصفح قائمة الفطور للاطلاع على فطور فان والمنيمن والبيشي والغوزلمة. اسأل فريقنا عن خيارات العشاء والوافل والحلوى والشاي والقهوة المتاحة وأسعارها يوم زيارتك.',
 'zh':'菜单可查看凡城早餐、menemen 炒蛋、pişi 炸面包和 gözleme 馅饼。晚餐、华夫饼、甜点、茶和咖啡当天供应情况及价格，请向店方确认。',
}
for language, visit_text in VISIT_INFO_COPY.items():
    COPY[language]['visitText'] = visit_text

SEO_COPY = json.loads((Path(__file__).parent/'reservation_seo_content.json').read_text())
for language, additions in SEO_COPY.items():
    COPY[language]['questions'].extend(additions['questions'])
    COPY[language].update({k:v for k,v in additions.items() if k != 'questions'})

BOOKING_COPY = {
    'tr': ('Telefon (isteğe bağlı)', 'Doğrudan WhatsApp’tan yazın',
           'Taksim, Beyoğlu’nda 7/24 açık Pusula Lounge’a ön ödemesiz, tek tıkla WhatsApp’tan masa ayırtın. Serpme Van kahvaltısı (08:00–17:00), waffle ve akşam yemeği.'),
    'en': ('Phone (optional)', 'Message us directly on WhatsApp',
           'Book a table in 1 tap on WhatsApp at Pusula Lounge in Taksim, Istanbul. Open 24/7 with no prepayment — Van breakfast (08:00–17:00), waffles & dinner.'),
    'ru': ('Телефон (необязательно)', 'Написать напрямую в WhatsApp',
           'Забронируйте столик в 1 клик через WhatsApp в Pusula Lounge в Таксиме, Стамбул. Круглосуточно, без предоплаты: ванский завтрак, вафли и ужин.'),
    'ko': ('전화번호 (선택)', 'WhatsApp으로 바로 문의',
           '이스탄불 탁심 24시간 운영 Pusula Lounge에서 WhatsApp 원터치로 테이블을 예약하세요. 선결제 없음 · 반 지역식 아침 식사, 와플, 저녁 식사.'),
    'ar': ('رقم الهاتف (اختياري)', 'راسلنا مباشرةً عبر واتساب',
           'احجز طاولة بنقرة واحدة عبر واتساب في Pusula Lounge بتقسيم، إسطنبول. مفتوح 24 ساعة بدون دفع مسبق: فطور فان، وافل وعشاء.'),
    'zh': ('电话号码（选填）', '直接通过 WhatsApp 联系',
           '在伊斯坦布尔塔克西姆24小时营业的 Pusula Lounge，一键通过 WhatsApp 预约餐桌。无需预付，提供凡城早餐、华夫饼与晚餐。'),
}

INSTANT_WA_COPY = {
    'tr': dict(
        title='Taksim Kahvaltı ve Masa Rezervasyonu | Pusula Lounge',
        cta='WhatsApp’tan Tek Tıkla Masa Ayırt',
        trust='Form doldurmadan anında yazın · Ön ödeme yok · 7/24 açık',
        divider='Veya tarih, saat ve kişi sayısıyla hazır mesaj oluşturun:',
        pills=[
            ('Van Kahvaltısı (08:00–17:00)', 'Merhaba, Pusula Lounge’da serpme Van kahvaltısı için masa ayırtmak istiyorum.'),
            ('Waffle & Kahve', 'Merhaba, Pusula Lounge’da waffle ve kahve için masa ayırtmak istiyorum.'),
            ('Akşam Yemeği', 'Merhaba, Pusula Lounge’da akşam yemeği için masa ayırtmak istiyorum.'),
        ],
    ),
    'en': dict(
        title='Reserve a Table in Taksim · 1-Tap WhatsApp | Pusula 24/7',
        cta='Book a Table on WhatsApp (1-Tap)',
        trust='No form required · No prepayment · Open 24/7 near İstiklal',
        divider='Or prepare a pre-filled message with date, time and guests:',
        pills=[
            ('Van Breakfast (08:00–17:00)', 'Hello, I would like to book a table for Van Turkish breakfast at Pusula Lounge.'),
            ('Waffles & Coffee', 'Hello, I would like to book a table for waffles and coffee at Pusula Lounge.'),
            ('Dinner', 'Hello, I would like to book a table for dinner at Pusula Lounge.'),
        ],
    ),
    'ru': dict(
        title='Бронь столика в Таксиме · WhatsApp в 1 клик | Pusula 24/7',
        cta='Забронировать в WhatsApp в 1 клик',
        trust='Без заполнения формы · Без предоплаты · Открыто 24/7',
        divider='Или подготовьте сообщение с датой, временем и числом гостей:',
        pills=[
            ('Ванский завтрак (08:00–17:00)', 'Здравствуйте! Хочу забронировать столик на ванский завтрак в Pusula Lounge.'),
            ('Вафли и кофе', 'Здравствуйте! Хочу забронировать столик на вафли и кофе в Pusula Lounge.'),
            ('Ужин', 'Здравствуйте! Хочу забронировать столик на ужин в Pusula Lounge.'),
        ],
    ),
    'ko': dict(
        title='탁심 테이블 예약 · WhatsApp 원터치 | Pusula Lounge 24시',
        cta='WhatsApp 원터치로 바로 예약하기',
        trust='양식 작성 불필요 · 선결제 없음 · 24시간 영업',
        divider='또는 날짜, 시간, 인원을 입력해 메시지를 준비하세요:',
        pills=[
            ('반 지역식 아침 식사', '안녕하세요. Pusula Lounge 아침 식사 테이블을 예약하고 싶습니다.'),
            ('와플 & 커피', '안녕하세요. Pusula Lounge 와플과 커피 테이블을 예약하고 싶습니다.'),
            ('저녁 식사', '안녕하세요. Pusula Lounge 저녁 식사 테이블을 예약하고 싶습니다.'),
        ],
    ),
    'ar': dict(
        title='حجز طاولة فطور في تقسيم عبر واتساب | Pusula Lounge',
        cta='اطلب طاولة عبر واتساب',
        trust='أرسل طلبك وانتظر تأكيد المطعم · بدون دفع مسبق',
        divider='أو جهّز رسالة بالتاريخ والوقت وعدد الضيوف:',
        pills=[
            ('طلب فطور فان', 'مرحباً، أود حجز طاولة لفطور فان في Pusula Lounge.'),
            ('وافل وقهوة', 'مرحباً، أود حجز طاولة للوافل والقهوة في Pusula Lounge.'),
            ('عشاء', 'مرحباً، أود حجز طاولة للعشاء في Pusula Lounge.'),
        ],
    ),
    'zh': dict(
        title='塔克西姆订位 · WhatsApp 一键预约 | Pusula Lounge 24小时',
        cta='一键通过 WhatsApp 预约餐桌',
        trust='无需填写表单 · 无需预付 · 24小时营业',
        divider='或填写日期、时间和人数生成预约消息：',
        pills=[
            ('凡城早餐 (08:00–17:00)', '您好，我想在 Pusula Lounge 预订凡城早餐餐桌。'),
            ('华夫饼与咖啡', '您好，我想在 Pusula Lounge 预订华夫饼和咖啡餐桌。'),
            ('晚餐', '您好，我想在 Pusula Lounge 预订晚餐餐桌。'),
        ],
    ),
}


FORM_COPY = {
    'tr': ('Rezervasyon Formu', 'Ad Soyad', 'örn. Ahmet Yılmaz', 'Telefon', '05XX XXX XX XX', 'Saat (İstanbul)', 'Kişi Sayısı', 'kişi', 'Masa Tercihi', 'İç Salon (Varsayılan)', 'Fark etmez', 'Özel Not', '(isteğe bağlı)', 'örn. Bebek sandalyesi, kutlama vb.', 'WhatsApp’ta Masa Talep Et', 'Formda ödeme alınmaz · Teyit bekleyin'),
    'en': ('Reservation Form', 'Full name', 'e.g. Alex Smith', 'Phone', '+90 5XX XXX XX XX', 'Time (Istanbul)', 'Party size', 'guests', 'Table preference', 'Indoors (default)', 'No preference', 'Special note', '(optional)', 'e.g. High chair or celebration', 'Request a table on WhatsApp', 'No payment here · Wait for confirmation'),
    'ru': ('Форма бронирования', 'Имя и фамилия', 'Напр. Анна Иванова', 'Телефон', '+90 5XX XXX XX XX', 'Время (Стамбул)', 'Число гостей', 'гост.', 'Предпочтение по столу', 'В зале (по умолчанию)', 'Без предпочтений', 'Пожелания', '(необязательно)', 'Напр. детский стульчик или праздник', 'Запросить столик в WhatsApp', 'Без оплаты · Дождитесь подтверждения'),
    'ko': ('예약 양식', '성명', '예: 김민지', '전화번호', '+90 5XX XXX XX XX', '시간 (이스탄불)', '인원', '명', '좌석 선호', '실내 (기본)', '상관없음', '특별 요청', '(선택)', '예: 유아용 의자, 기념일', 'WhatsApp으로 예약 요청', '결제 없음 · 예약 확인을 기다려 주세요'),
    'ar': ('نموذج الحجز', 'الاسم الكامل', 'مثال: أحمد علي', 'الهاتف', '+90 5XX XXX XX XX', 'الوقت (إسطنبول)', 'عدد الضيوف', 'ضيف', 'تفضيل الطاولة', 'الصالة الداخلية (افتراضي)', 'لا تفضيل', 'ملاحظة خاصة', '(اختياري)', 'مثال: كرسي أطفال أو احتفال', 'اطلب طاولة عبر واتساب', 'لا دفع هنا · انتظر التأكيد'),
    'zh': ('订位表单', '姓名', '例如：张伟', '电话', '+90 5XX XXX XX XX', '时间（伊斯坦布尔）', '人数', '位', '座位偏好', '室内（默认）', '无偏好', '特殊备注', '（选填）', '例如：儿童座椅或庆祝活动', '通过 WhatsApp 请求订位', '无需付款 · 请等待确认'),
}


def e(s): return html.escape(str(s), quote=True)
def json_text(v): return json.dumps(v,ensure_ascii=False).replace('<','\\u003c')
def asset(path):
    digest=hashlib.sha256((ROOT/path.lstrip('/')).read_bytes()).digest()
    return f'{path}?v={digest.hex()[:12]}', 'sha256-'+base64.b64encode(digest).decode()
def ref(path,kind):
    url,sri=asset(path)
    return f'<link rel="stylesheet" href="{url}" integrity="{sri}" crossorigin="anonymous">' if kind=='css' else f'<script src="{url}" defer integrity="{sri}" crossorigin="anonymous"></script>'
def icon(path, size=18):
    return f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{path}</svg>'

CALENDAR = icon('<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4m8-4v4"/>', 12)
CLOCK = icon('<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>', 12)
CHAT = icon('<path d="M21 11.5a9 9 0 0 1-12.9 8.1L3 21l1.4-5.1A9 9 0 1 1 21 11.5Z"/>')
SHIELD = icon('<path d="M12 22s8-3 8-10V5l-8-3-8 3v7c0 7 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/>', 13)
TIMES = ''.join(f'<option value="{hour:02d}:{minute:02d}">{hour:02d}:{minute:02d}</option>'
                for hour in range(24) for minute in (0, 30))
ARROW='<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M4 12h15m-6-6 6 6-6 6"/></svg>'
for lang,(language,path,locale) in LANGS.items():
    c=COPY[lang]
    _, direct_label, c['description'] = BOOKING_COPY[lang]
    wa = INSTANT_WA_COPY[lang]
    c['title'] = wa['title']
    if lang == 'ar':
        c['description'] = 'اطلب طاولة في بوصلة لاونج قرب شارع الاستقلال في تقسيم. فطور فان من 08:00 إلى 17:00. أرسل التاريخ والوقت وعدد الأشخاص عبر واتساب وانتظر تأكيد المطعم.'
    elif lang == 'tr':
        c['title'] = 'Taksim Kahvaltı ve Masa Rezervasyonu | Pusula Lounge'
        c['description'] = 'İstiklal yakınında Van kahvaltısı için 08.00–17.00 arasında bir saat seçin. Tarihi ve kişi sayısını WhatsApp üzerinden iletin, ekipten yanıt bekleyin.'
    (heading, name_label, name_example, phone_label, phone_example, time_label, guests_label,
     guest_unit, table_label, indoor, no_preference, note_label, optional, note_example,
     submit_label, confirmation) = FORM_COPY[lang]
    message_copy = {key:c[key] for key in ['date','time','guests','name','phone','note','visitTypeMessage','copied','copyFallback','required','dateError','timeError','guestsError','nameError','phoneError','intro','outro']}
    message_copy.update(name=name_label, guests=guests_label, phone=phone_label, note=note_label, table=table_label)
    direct_url = 'https://wa.me/905078162994?text=' + quote(c['intro'])
    prompts = ''.join('\n' + message_copy[k] + ': …' for k in ('date','time','guests'))
    quick_pills_html = ''.join(
        f'<a class="quick-wa-pill" href="https://wa.me/905078162994?text={quote(msg + prompts)}" rel="noreferrer">{e(label)}</a>'
        for label, msg in wa['pills']
    )
    url=BASE+path; home='/' if lang=='tr' else f'/{lang}/'; menu='/menu/' if lang=='tr' else f'/{lang}/menu/'
    breakfast_hours=e(c['breakfast']).replace('08:00–17:00','<bdi dir="ltr">08:00–17:00</bdi>') if lang=='ar' else e(c['breakfast'])
    location='/konum/' if lang=='tr' else f'/{lang}/location/' if lang in ('ru','ar') else '/en/location/'
    guide = {'tr':'/kahvalti-rehberi/', 'en':'/en/breakfast-guide/', 'ar':'/ar/breakfast/', 'ru':'/ru/breakfast/'}.get(lang, menu+'#kahvalti')
    alternates='\n'.join(f'<link rel="alternate" hreflang="{l}" href="{BASE+p}">' for l,(_,p,_) in LANGS.items())+f'\n<link rel="alternate" hreflang="x-default" href="{BASE}/en/reservation/">'
    switch=''.join(f'<a href="{p}" lang="{l}" hreflang="{l}" dir="auto"'+(' aria-current="page"' if l==lang else '')+f'>{label}</a>' for l,(label,p,_) in LANGS.items())
    restaurant=apply_restaurant_location({'@type':'Restaurant','@id':BASE+'/#restaurant','name':'Pusula Lounge','url':BASE+'/','telephone':'+905078162994','address':{'@type':'PostalAddress','streetAddress':ADDRESS.split(', Beyoğlu')[0],'addressLocality':'Beyoğlu','addressRegion':'İstanbul','addressCountry':'TR'},'hasMap':MAPS_PROFILE,'hasMenu':BASE+menu,'servesCuisine':['Turkish','Van breakfast'],'image':[BASE+'/assets/gallery/pusula-sofrasi-share.jpg'],'logo':BASE+'/assets/pusula-amblem.png','acceptsReservations':url,'contactPoint':{'@type':'ContactPoint','contactType':'reservations','telephone':'+905078162994','url':url},'sameAs':['https://www.google.com/search?kgmid=/g/11m7457wsw']})
    restaurant['hasMenu'] = [
        {'@type':'Menu','@id':BASE+p+'#menu','url':BASE+p,'inLanguage':language}
        for language,p in MENUS.items()
    ]
    restaurant['sameAs'].append('https://www.instagram.com/pusulalounge/')
    graph=[restaurant, {'@type':'WebSite','@id':BASE+'/#website','url':BASE+'/','name':'Pusula Lounge','inLanguage':list(LANGS),'publisher':{'@id':BASE+'/#restaurant'}}, {'@type':'WebPage','@id':url+'#webpage','url':url,'name':c['title'],'description':c['description'],'inLanguage':lang,'about':{'@id':BASE+'/#restaurant'},'isPartOf':{'@id':BASE+'/#website'},'breadcrumb':{'@id':url+'#breadcrumb'},'hasPart':{'@id':url+'#faq'}}, {'@type':'BreadcrumbList','@id':url+'#breadcrumb','itemListElement':[{'@type':'ListItem','position':1,'name':c['home'],'item':BASE+home},{'@type':'ListItem','position':2,'name':c['reservation'],'item':url}]}, {'@type':'FAQPage','@id':url+'#faq','inLanguage':lang,'mainEntity':[{'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':a}} for q,a in c['questions']]}]
    webpage=next(node for node in graph if node['@type']=='WebPage')
    webpage.update({'mainEntity':{'@id':BASE+'/#restaurant'},'primaryImageOfPage':{'@type':'ImageObject','url':BASE+'/assets/gallery/pusula-sofrasi-600.webp','contentUrl':BASE+'/assets/gallery/pusula-sofrasi-600.webp','caption':c['alt'],'inLanguage':lang,'width':1200,'height':800},'relatedLink':[BASE+menu,BASE+location,BASE+guide]})
    webpage['workTranslation']=[{'@id':BASE+p+'#webpage'} for l,(_,p,_) in LANGS.items() if l!=lang]
    if lang!='tr': webpage['translationOfWork']={'@id':BASE+'/rezervasyon/#webpage'}
    def field(id,label,type='text',extra='',label_icon=''):
        return f'<div class="field"><label for="{id}">{label_icon}{e(label)}</label><input id="{id}" name="{id}" type="{type}" required aria-describedby="{id}-error" {extra}><span class="field-error" id="{id}-error"></span></div>'
    faq=''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p>'+ (f'<p><a href="{menu}#kahvalti">{e(c["menu"])}</a></p>' if i==3 else f'<p><a href="{location}">{e(c["visitDetails"])}</a></p>' if i==4 else '')+'</details>' for i,(q,a) in enumerate(c['questions']))
    metadata=''.join(f'<meta property="og:{key}" content="{e(value)}">' for key,value in {'type':'website','site_name':'Pusula Lounge','title':c['title'],'description':c['description'],'url':url,'locale':locale,'image':BASE+'/assets/gallery/pusula-sofrasi-share.jpg','image:width':1200,'image:height':800,'image:alt':c['alt']}.items())
    metadata+=''.join(f'<meta property="og:locale:alternate" content="{loc}">' for l,(_,_,loc) in LANGS.items() if l!=lang)
    metadata+=''.join(f'<meta name="twitter:{key}" content="{e(value)}">' for key,value in {'card':'summary_large_image','title':c['title'],'description':c['description'],'image':BASE+'/assets/gallery/pusula-sofrasi-share.jpg','image:alt':c['alt']}.items())
    page=f'''<!doctype html>
<html lang="{lang}"{(' dir="rtl"' if lang=='ar' else '')}>
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#f4c430">
<title>{e(c['title'])}</title><meta name="description" content="{e(c['description'])}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<link rel="canonical" href="{url}">
{alternates}
{metadata}
<link rel="icon" href="/assets/pusula-amblem.png">
{ref('/assets/menu/fonts.css','css')}
{ref('/rezervasyon/reservation.css','css')}
<script type="application/ld+json">{json_text({'@context':'https://schema.org','@graph':graph})}</script>
<script id="reservation-copy" type="application/json">{json_text(message_copy)}</script>
{ref('/rezervasyon/reservation.js','js')}
{ref('/ads-measurement.js','js') + chr(10) if lang in ('tr','en','ru','ar') else ''}</head>
<body>
<a class="skip-link" href="#reservation-form">{e(c['skip'])}</a>
<header class="reservation-header"><div class="header-inner"><a class="brand" href="{home}" aria-label="Pusula Lounge — {e(c['home'])}"><img src="/assets/pusula-lounges-logo-screen-180.webp?v=897b30b6a45a" alt="Pusula Lounge" width="80" height="75"></a><nav class="site-nav" aria-label="{e(c['home'])}"><a href="{menu}">{e(c['menu'])}</a><a href="{e(WALKING_DIRECTIONS)}" rel="noreferrer">{e(c['location'])}</a></nav><a class="header-phone" href="tel:+905078162994" dir="ltr">+90 507 816 29 94</a></div></header>
<main class="reservation-layout">
<section class="reservation-sheet" aria-labelledby="form-title">
<h1 id="form-title">{e(heading)}</h1>
<div class="instant-whatsapp-card" role="region" aria-label="{e(wa['cta'])}">
<a class="instant-wa-btn" id="direct-whatsapp-hero" href="{e(direct_url)}" rel="noreferrer">{CHAT}<span>{e(wa['cta'])}</span>{ARROW}</a>
<p class="instant-wa-trust">{SHIELD}<span>{e(wa['trust'])}</span></p>
<div class="quick-wa-pills">{quick_pills_html}</div>
</div>
<p class="form-divider">{e(wa['divider'])}</p>
<div id="reservation-ad-preferences"></div>
<form id="reservation-form" novalidate aria-labelledby="form-title" aria-describedby="request-note">
{field('name',name_label,extra=f'autocomplete="name" maxlength="100" placeholder="{e(name_example)}"')}
{field('phone',phone_label,'tel',f'autocomplete="tel" maxlength="25" placeholder="{e(phone_example)}" dir="ltr"')}
{field('date',c['date'],'date',extra='dir="ltr"',label_icon=CALENDAR)}
<div class="field"><label for="time">{CLOCK}{e(time_label)}</label>
<select id="time" name="time" dir="ltr" required aria-describedby="time-error">{TIMES}</select><span class="field-error" id="time-error"></span></div>
<div class="field"><label for="guests">{e(guests_label)}</label>
<div class="guest-stepper">
<button type="button" id="guest-minus" aria-label="{e(c['less'])}">−</button>
<div class="guest-count"><input id="guests" name="guests" type="number" value="2" min="1" max="999" step="1" inputmode="numeric" required aria-describedby="guests-error"><span aria-hidden="true">{e(guest_unit)}</span></div>
<button type="button" id="guest-plus" aria-label="{e(c['more'])}">+</button>
</div><span class="field-error" id="guests-error"></span></div>
<div class="field"><label for="table">{e(table_label)}</label>
<select id="table" name="table"><option value="indoor">{e(indoor)}</option><option value="any">{e(no_preference)}</option></select></div>
<div class="field"><label for="note">{e(note_label)} <span class="optional">{e(optional)}</span></label>
<textarea id="note" name="note" rows="1" maxlength="500" placeholder="{e(note_example)}"></textarea></div>
<select id="visit-type" name="visitType" hidden>
<option value=""></option>{''.join(f'<option value="{e(value)}">{e(label)}</option>' for value,label in c['visitTypes'].items())}
</select>
<button class="submit-button" type="submit" disabled>{CHAT}<span>{e(submit_label)}</span>{ARROW}</button>
<p class="privacy-note" id="request-note">{SHIELD}<span>{e(confirmation)}</span></p>
</form>

<section id="request-summary" class="request-summary" hidden aria-labelledby="summary-title"><h2 id="summary-title" tabindex="-1">{e(c['ready'])}</h2><p>{e(c['readyText'])}</p><a class="submit-button" id="whatsapp-request" href="https://wa.me/905078162994" rel="noreferrer"><span>{e(c['open'])}</span>{ARROW}</a><label for="request-text">{e(c['message'])}</label><textarea id="request-text" readonly rows="8" dir="auto"></textarea><div class="secondary-actions"><button type="button" id="copy-request">{e(c['copy'])}</button><button type="button" id="edit-request">{e(c['edit'])}</button><a id="sms-request" href="sms:+905078162994">{e(c['sms'])}</a></div><p id="copy-status" role="status" aria-live="polite"></p></section>
<div class="direct-contact"><a class="direct-whatsapp" id="direct-whatsapp" href="{e(direct_url)}" rel="noreferrer">{e(direct_label)}</a><a href="tel:+905078162994">{e(c['call'])} <bdi>+90 507 816 29 94</bdi></a></div>
</section>
<details class="venue-details"><summary>{e(c["visitDetails"])}</summary><figure><img src="/assets/gallery/pusula-sofrasi-600.webp" srcset="/assets/gallery/pusula-sofrasi-600.webp 600w, /assets/gallery/pusula-sofrasi-1200.webp 1200w" sizes="(max-width: 800px) calc(100vw - 40px), 400px" width="1200" height="800" alt="{e(c['alt'])}" loading="lazy" decoding="async"><figcaption>{e(c['photo'])}</figcaption></figure><div class="visit-info"><p>{e(c['visitText'])}</p><p class="breakfast-hours">{breakfast_hours}</p><address dir="auto">{e(ADDRESS)}</address><div class="visit-links"><a href="{menu}">{e(c['menu'])}</a><a href="{e(WALKING_DIRECTIONS)}" rel="noreferrer">{e(c['location'])}</a><a href="{location}">{e(c['visitDetails'])}</a><a href="{guide}">{e(c['guide'])}</a></div></div></details>
<section class="reservation-faq" id="faq" aria-labelledby="faq-title"><h2 id="faq-title">{e(c['faqTitle'])}</h2><div>{faq}</div></section>
<nav class="language-switch site-languages" aria-label="{e(c['languages'])}">{switch}</nav>
</main>
<footer class="reservation-footer"><a href="{home}">Pusula Lounge</a><span>İstiklal · Beyoğlu · İstanbul</span><a href="tel:+905078162994" dir="ltr">+90 507 816 29 94</a></footer>
</body></html>'''
    output=ROOT/path.lstrip('/')/'index.html'; output.parent.mkdir(parents=True, exist_ok=True); output.write_text(page)
# External scripts are hash-authorized by the existing CSP, so regenerate only the allowlist.
config=ROOT/'vercel.json'
if config.exists():
    v=json.loads(config.read_text())
    hashes=set(re.findall(r"'((?:sha256|sha384|sha512)-[^']+)'", next(item['value'] for group in v['headers'] for item in group['headers'] if item['key']=='Content-Security-Policy')))
    for p in ROOT.rglob('*.html'):
        if '.git' in p.parts: continue
        text=p.read_text()
        for sri in re.findall(r'<script\b[^>]*\bintegrity="([^"]+)"',text): hashes.update(sri.split())
    for header in v['headers']:
        for item in header['headers']:
            if item['key']=='Content-Security-Policy':
                item['value']=re.sub(r"script-src [^;]+;",'script-src '+ ' '.join("'"+x+"'" for x in sorted(hashes))+';',item['value'])
    config.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
print('Built six localized reservation pages and refreshed script CSP hashes.')
