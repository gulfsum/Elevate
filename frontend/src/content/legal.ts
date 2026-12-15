/**
 * Plain-language Privacy Policy and Terms of Use, in English and Arabic.
 * Store listings link to /legal/privacy (Apple and Google require a privacy policy URL).
 * {support} is replaced with NEXT_PUBLIC_SUPPORT_EMAIL. Update UPDATED when the text changes.
 */
export const UPDATED = "15 December 2026";
type Doc = { title: string; intro: string; sections: { h: string; p: string[] }[] };

export const PRIVACY: Record<"en" | "ar", Doc> = {
  en: {
    title: "Privacy Policy",
    intro: "EUNOIA is a wellbeing app. This page explains, in plain words, what we collect, why, who helps us run the app, and the choices you have.",
    sections: [
      { h: "What EUNOIA is", p: ["EUNOIA supports everyday mental wellbeing with short sessions, check-ins, a journal and an AI companion. It is not therapy, not a medical service and not an emergency service. It's for adults aged 18 and over."] },
      { h: "What we collect", p: [
        "Your account: email address, the name you choose, and your password (stored only as a secure hash).",
        "What you choose to share in the app: check-ins, journal entries, session answers, check-up answers, companion conversations, your plan and Support Circle. Written content is encrypted in our database.",
        "Settings: language, reminder times, appearance and similar choices.",
        "Usage statistics: which screens and features are used and when, so we can improve the app. Never what you write, feel or choose. You can turn this off in Settings.",
        "Feedback you send us, with the screen you were on.",
        "Purchases: if you subscribe, Apple, Google or our payment provider tells us your plan and its status. We never see your card details.",
      ] },
      { h: "Why we use it", p: ["To run the app for you, keep your account secure, show your progress, send the reminders you turn on, offer safety resources when something you write suggests you may be in danger, and understand which features help. We don't sell your data, we don't show ads, and we don't use advertising trackers."] },
      { h: "The AI companion", p: ["If you turn on the AI companion, your messages are sent to our AI provider, Anthropic, to write replies. This only happens after you agree, and you can turn it off at any time in Settings. Your conversations are not used to train AI models unless you opt in."] },
      { h: "Who helps us run EUNOIA", p: [
        "Hosting and database providers store the app and its data. Anthropic writes AI companion replies (only if you turn it on). Apple, Google and RevenueCat handle in-app subscriptions. Stripe handles web payments. Sentry receives error reports, with personal content removed. Spotify is used only if you connect it for Your Soundtrack.",
        "Each of these only gets what it needs for its job. Some are based outside your country, so your data may be processed abroad with appropriate safeguards.",
      ] },
      { h: "Safety", p: ["EUNOIA checks what you write for signs that you might be in danger so it can show help right away. These checks run on clear rules inside EUNOIA. We keep a minimal record that a safety message was shown (not what you wrote) for up to a year, to keep the feature working well."] },
      { h: "How long we keep data", p: ["We keep your data while you have an account. When you delete your account, your data is deleted from the live system straight away and disappears from backups within 30 days. Records we must keep for payments or the law are kept only as long as required."] },
      { h: "Your choices and rights", p: ["In Settings you can download all your data, change your privacy choices, turn usage statistics on or off, and delete your account. You can also ask us to access, correct or delete your data, or object to how it's used, by writing to {support}."] },
      { h: "Security", p: ["Data is encrypted in transit and at rest, written content has an extra layer of encryption, sign-in tokens on your phone are kept in the device's secure storage, and staff tools never show journal entries, conversations or answers."] },
      { h: "Changes and contact", p: ["If we change this policy in a meaningful way, we'll tell you in the app. Questions: {support}."] },
    ],
  },
  ar: {
    title: "سياسة الخصوصية",
    intro: "EUNOIA تطبيق للعافية. توضّح هذه الصفحة بكلمات بسيطة ما نجمعه، ولماذا، ومن يساعدنا في تشغيل التطبيق، والخيارات المتاحة لك.",
    sections: [
      { h: "ما هو EUNOIA", p: ["يدعم EUNOIA العافية النفسية اليومية من خلال جلسات قصيرة، ومتابعة يومية، ومذكّرات، ورفيق ذكاء اصطناعي. وهو ليس علاجًا نفسيًا، ولا خدمة طبية، ولا خدمة طوارئ. وهو مخصص للبالغين من عمر 18 عامًا فأكثر."] },
      { h: "ما الذي نجمعه", p: [
        "حسابك: البريد الإلكتروني، والاسم الذي تختاره، وكلمة المرور (تُخزَّن فقط على شكل تجزئة آمنة).",
        "ما تختار مشاركته في التطبيق: المتابعات اليومية، والمذكّرات، وإجابات الجلسات والاستبيانات، ومحادثات الرفيق، وخطتك، ودائرة دعمك. المحتوى المكتوب مشفّر في قاعدة بياناتنا.",
        "الإعدادات: اللغة، وأوقات التذكير، والمظهر، وخيارات مشابهة.",
        "إحصاءات الاستخدام: أي الشاشات والميزات تُستخدم ومتى، لنحسّن التطبيق. ولا تشمل أبدًا ما تكتبه أو تشعر به أو تختاره. ويمكنك إيقافها من الإعدادات.",
        "الملاحظات التي ترسلها إلينا، مع الشاشة التي كنت فيها.",
        "المشتريات: إن اشتركت، تخبرنا Apple أو Google أو مزوّد الدفع بخطتك وحالتها. ولا نرى أبدًا بيانات بطاقتك.",
      ] },
      { h: "لماذا نستخدمها", p: ["لتشغيل التطبيق لك، وحماية حسابك، وعرض تقدّمك، وإرسال التذكيرات التي تفعّلها، وعرض موارد الأمان حين يشير ما تكتبه إلى أنك قد تكون في خطر، ولفهم الميزات التي تساعد. لا نبيع بياناتك، ولا نعرض إعلانات، ولا نستخدم أدوات تتبّع إعلانية."] },
      { h: "رفيق الذكاء الاصطناعي", p: ["إن فعّلت رفيق الذكاء الاصطناعي، تُرسَل رسائلك إلى مزوّدنا للذكاء الاصطناعي، Anthropic، لكتابة الردود. ولا يحدث ذلك إلا بعد موافقتك، ويمكنك إيقافه في أي وقت من الإعدادات. ولا تُستخدم محادثاتك لتدريب نماذج الذكاء الاصطناعي إلا إن اخترت ذلك."] },
      { h: "من يساعدنا في تشغيل EUNOIA", p: [
        "يخزّن مزوّدو الاستضافة وقواعد البيانات التطبيق وبياناته. وتكتب Anthropic ردود رفيق الذكاء الاصطناعي (فقط إن فعّلته). وتتولى Apple وGoogle وRevenueCat الاشتراكات داخل التطبيق. وتتولى Stripe المدفوعات عبر الويب. وتتلقى Sentry تقارير الأخطاء بعد إزالة المحتوى الشخصي. ولا تُستخدم Spotify إلا إن ربطتها بميزة «موسيقاك».",
        "لا يحصل كل منهم إلا على ما يحتاجه لأداء مهمته. وبعضهم خارج بلدك، لذا قد تُعالَج بياناتك في الخارج مع ضمانات مناسبة.",
      ] },
      { h: "الأمان", p: ["يتحقق EUNOIA مما تكتبه بحثًا عن علامات تدل على أنك قد تكون في خطر، ليعرض المساعدة فورًا. وتعمل هذه الفحوصات وفق قواعد واضحة داخل EUNOIA. ونحتفظ بسجلّ مختصر بأن رسالة أمان قد عُرضت (لا بما كتبته) لمدة تصل إلى عام، لضمان عمل الميزة جيدًا."] },
      { h: "مدة الاحتفاظ بالبيانات", p: ["نحتفظ ببياناتك ما دام لديك حساب. وحين تحذف حسابك، تُحذف بياناتك من النظام فورًا وتختفي من النسخ الاحتياطية خلال 30 يومًا. أما السجلات التي يلزمنا الاحتفاظ بها للمدفوعات أو بموجب القانون، فنحتفظ بها فقط للمدة المطلوبة."] },
      { h: "خياراتك وحقوقك", p: ["من الإعدادات يمكنك تنزيل جميع بياناتك، وتغيير خيارات الخصوصية، وتشغيل إحصاءات الاستخدام أو إيقافها، وحذف حسابك. ويمكنك أيضًا أن تطلب منا الاطلاع على بياناتك أو تصحيحها أو حذفها، أو الاعتراض على طريقة استخدامها، بمراسلتنا على {support}."] },
      { h: "الحماية", p: ["البيانات مشفّرة أثناء النقل وأثناء التخزين، وللمحتوى المكتوب طبقة تشفير إضافية، وتُحفظ رموز تسجيل الدخول على هاتفك في التخزين الآمن للجهاز، ولا تعرض أدوات الفريق أبدًا المذكّرات أو المحادثات أو الإجابات."] },
      { h: "التغييرات والتواصل", p: ["إن غيّرنا هذه السياسة تغييرًا مهمًا، فسنخبرك داخل التطبيق. للاستفسارات: {support}."] },
    ],
  },
};

export const TERMS: Record<"en" | "ar", Doc> = {
  en: {
    title: "Terms of Use",
    intro: "These terms are the agreement between you and EUNOIA when you use the app. We've kept them short and plain.",
    sections: [
      { h: "A wellbeing app, not a medical service", p: ["EUNOIA offers self-guided wellbeing content, check-ins, a journal and an AI companion. It is not therapy, does not diagnose or treat any condition, and does not replace a doctor, psychologist or other professional. Check-up questionnaires can point to things worth attention, but their results are not a diagnosis."] },
      { h: "Not for emergencies", p: ["EUNOIA is not an emergency service and isn't monitored by people in real time. If you are in danger or thinking about harming yourself, call your local emergency number or use the help numbers shown under Need a moment."] },
      { h: "The AI companion", p: ["The companion is an AI. It can be wrong, and it doesn't know you the way a person does. Don't rely on it for medical, legal or financial decisions."] },
      { h: "Who can use EUNOIA", p: ["You must be 18 or older. Keep your password private; you're responsible for activity on your account."] },
      { h: "Your content", p: ["What you write stays yours. You let us store and process it only to provide the app to you, as described in the Privacy Policy. Please don't use EUNOIA to harm others, break the law or attack the service."] },
      { h: "Beta", p: ["During the beta, features may change, and some may be added or removed. Premium features may be free while the beta runs. We'll tell you before anything you pay for changes."] },
      { h: "Subscriptions", p: ["Paid plans renew automatically until you cancel. In the iPhone or Android app, payment is taken by Apple or Google and you manage or cancel in your store account settings, at least 24 hours before the period ends. On the web you can cancel in Plan. Cancelling keeps access until the end of the period you've paid for. Refunds in the apps are handled by Apple or Google under their policies."] },
      { h: "Ending your account", p: ["You can delete your account at any time in Settings. We may suspend an account that is used to harm others or abuse the service."] },
      { h: "Liability", p: ["We work hard to keep EUNOIA available and accurate, but we provide it as it is. To the extent the law allows, we're not liable for indirect losses or for decisions made based on the app's content. Nothing here limits rights you have under consumer law."] },
      { h: "Changes and contact", p: ["We may update these terms; if a change matters, we'll tell you in the app first. Questions: {support}."] },
    ],
  },
  ar: {
    title: "شروط الاستخدام",
    intro: "هذه الشروط هي الاتفاق بينك وبين EUNOIA حين تستخدم التطبيق. حرصنا على أن تكون قصيرة وواضحة.",
    sections: [
      { h: "تطبيق للعافية، لا خدمة طبية", p: ["يقدّم EUNOIA محتوى عافية ذاتي التوجيه، ومتابعة يومية، ومذكّرات، ورفيق ذكاء اصطناعي. وهو ليس علاجًا نفسيًا، ولا يشخّص أي حالة أو يعالجها، ولا يحلّ محل الطبيب أو الأخصائي النفسي أو غيرهما من المختصين. قد تشير الاستبيانات إلى أمور تستحق الانتباه، لكن نتائجها ليست تشخيصًا."] },
      { h: "ليس للحالات الطارئة", p: ["EUNOIA ليس خدمة طوارئ، ولا يراقبه أشخاص بشكل لحظي. إن كنت في خطر أو تفكر في إيذاء نفسك، فاتصل برقم الطوارئ المحلي أو استخدم أرقام المساعدة الظاهرة في «أحتاج لحظة»."] },
      { h: "رفيق الذكاء الاصطناعي", p: ["الرفيق ذكاء اصطناعي. قد يخطئ، ولا يعرفك كما يعرفك إنسان. لا تعتمد عليه في قرارات طبية أو قانونية أو مالية."] },
      { h: "من يمكنه استخدام EUNOIA", p: ["يجب أن يكون عمرك 18 عامًا أو أكثر. حافظ على سرية كلمة مرورك، فأنت مسؤول عن النشاط على حسابك."] },
      { h: "المحتوى الخاص بك", p: ["ما تكتبه يبقى ملكك. وأنت تسمح لنا بتخزينه ومعالجته فقط لتقديم التطبيق لك، كما هو موضح في سياسة الخصوصية. يُرجى عدم استخدام EUNOIA لإيذاء الآخرين أو مخالفة القانون أو مهاجمة الخدمة."] },
      { h: "النسخة التجريبية", p: ["خلال النسخة التجريبية قد تتغير الميزات، وقد يُضاف بعضها أو يُزال. وقد تكون ميزات الباقة المميزة مجانية طوال فترة التجربة. وسنخبرك قبل أي تغيير يخص ما تدفع مقابله."] },
      { h: "الاشتراكات", p: ["تتجدد الخطط المدفوعة تلقائيًا حتى تلغيها. في تطبيق iPhone أو Android، تتولى Apple أو Google الدفع، وتدير الاشتراك أو تلغيه من إعدادات حسابك في المتجر، قبل 24 ساعة على الأقل من نهاية الفترة. وعلى الويب يمكنك الإلغاء من صفحة «الخطة». والإلغاء يُبقي وصولك حتى نهاية الفترة التي دفعت مقابلها. وتتولى Apple أو Google المبالغ المستردة داخل التطبيقات وفق سياساتهما."] },
      { h: "إنهاء حسابك", p: ["يمكنك حذف حسابك في أي وقت من الإعدادات. وقد نعلّق حسابًا يُستخدم لإيذاء الآخرين أو إساءة استخدام الخدمة."] },
      { h: "المسؤولية", p: ["نعمل بجدّ لإبقاء EUNOIA متاحًا ودقيقًا، لكننا نقدّمه كما هو. وبالقدر الذي يسمح به القانون، لسنا مسؤولين عن الخسائر غير المباشرة أو عن قرارات اتُّخذت بناءً على محتوى التطبيق. ولا يحدّ أي شيء هنا من حقوقك بموجب قانون حماية المستهلك."] },
      { h: "التغييرات والتواصل", p: ["قد نحدّث هذه الشروط، وإن كان التغيير مهمًا فسنخبرك داخل التطبيق أولًا. للاستفسارات: {support}."] },
    ],
  },
};
