# Orden de la interfaz: sonido en Audio, luz en General, explicaciones y aviso fijo.
# (en, pt, fr, de, it, ja, zh, ko, ru, th, sv, pl, tr)
T = {
    "Sonido de Windows": (
        "Windows sound", "Som do Windows", "Son de Windows", "Windows-Ton", "Audio di Windows", "Windows のサウンド",
        "Windows 声音", "Windows 소리", "Звук Windows", "เสียงของ Windows", "Windows-ljud", "Dźwięk Windows",
        "Windows sesi"),
    "Luz del control": (
        "Controller light", "Luz do controle", "Lumière de la manette", "Licht des Controllers", "Luce del controller",
        "コントローラーのライト", "手柄灯光", "컨트롤러 라이트", "Подсветка геймпада", "ไฟของจอย", "Handkontrollens ljus",
        "Światło kontrolera", "Kumanda ışığı"),
    "Con el parlante:": (
        "With the speaker:", "Com o alto-falante:", "Avec le haut-parleur :", "Mit dem Lautsprecher:",
        "Con l’altoparlante:", "スピーカーのとき:", "使用扬声器时：", "스피커일 때:", "С динамиком:", "เมื่อใช้ลำโพง:",
        "Med högtalaren:", "Z głośnikiem:", "Hoparlörle:"),
    "Con los audífonos:": (
        "With headphones:", "Com fones de ouvido:", "Avec les écouteurs :", "Mit Kopfhörern:", "Con le cuffie:",
        "ヘッドホンのとき:", "使用耳机时：", "헤드폰일 때:", "С наушниками:", "เมื่อใช้หูฟัง:", "Med hörlurar:",
        "Ze słuchawkami:", "Kulaklıkla:"),
    "Por dónde suena el control. «Automático» cambia solo al enchufar o desenchufar audífonos en el control.": (
        "Where the controller plays sound. “Automatic” switches by itself when you plug headphones into the controller "
        "or unplug them.",
        "Por onde o controle toca o som. «Automático» muda sozinho ao conectar ou desconectar fones no controle.",
        "Par où la manette joue le son. « Automatique » bascule tout seul quand vous branchez ou débranchez des "
        "écouteurs sur la manette.",
        "Wo der Controller den Ton ausgibt. „Automatisch“ wechselt von selbst, wenn du Kopfhörer am Controller ein- "
        "oder aussteckst.",
        "Da dove suona il controller. «Automatico» cambia da solo quando colleghi o scolleghi le cuffie al controller.",
        "コントローラーのどこから音を出すか。「自動」はヘッドホンを抜き差しすると自動で切り替わります。",
        "手柄从哪里出声。“自动”会在手柄插拔耳机时自动切换。",
        "컨트롤러의 어디서 소리가 날지 정합니다. ‘자동’은 컨트롤러에 헤드폰을 꽂거나 뺄 때 알아서 바뀝니다.",
        "Куда геймпад выводит звук. «Автоматически» переключается само, когда вы подключаете или отключаете наушники.",
        "จอยจะส่งเสียงออกทางไหน «อัตโนมัติ» จะสลับเองเมื่อเสียบหรือถอดหูฟังที่จอย",
        "Var handkontrollen spelar ljudet. ”Automatiskt” växlar själv när du kopplar in eller ur hörlurar.",
        "Gdzie kontroler odtwarza dźwięk. „Automatycznie” przełącza się samo po podłączeniu lub odłączeniu słuchawek.",
        "Kumandanın sesi nereden vereceği. «Otomatik», kumandaya kulaklık takıp çıkardığınızda kendiliğinden değişir."),
    "Más calidad manda más datos por Bluetooth y puede cortarse. Si se corta, elige una opción más liviana.": (
        "Higher quality sends more data over Bluetooth and may cut out. If it does, choose a lighter option.",
        "Mais qualidade envia mais dados por Bluetooth e pode cortar. Se cortar, escolha uma opção mais leve.",
        "Plus de qualité envoie plus de données en Bluetooth et peut couper. Si ça coupe, choisissez une option plus "
        "légère.",
        "Mehr Qualität schickt mehr Daten per Bluetooth und kann aussetzen. Dann wähle eine leichtere Option.",
        "Più qualità invia più dati via Bluetooth e può interrompersi. Se succede, scegli un’opzione più leggera.",
        "高品質ほど Bluetooth で送るデータが増え、途切れやすくなります。途切れる場合は軽い設定を選んでください。",
        "质量越高，通过蓝牙发送的数据越多，可能断音。如果断音，请选择更轻量的选项。",
        "품질이 높을수록 블루투스로 보내는 데이터가 많아져 끊길 수 있습니다. 끊기면 더 가벼운 옵션을 고르세요.",
        "Чем выше качество, тем больше данных идёт по Bluetooth и звук может прерываться. Тогда выберите вариант полегче.",
        "คุณภาพสูงจะส่งข้อมูลผ่านบลูทูธมากขึ้นและอาจกระตุก ถ้ากระตุก ให้เลือกตัวเลือกที่เบากว่า",
        "Högre kvalitet skickar mer data via Bluetooth och kan hacka. Välj då ett lättare alternativ.",
        "Wyższa jakość wysyła więcej danych przez Bluetooth i może się przerywać. Wtedy wybierz lżejszą opcję.",
        "Yüksek kalite Bluetooth üzerinden daha çok veri gönderir ve kesilebilir. Kesilirse daha hafif bir seçenek seçin."),
    "De dónde toma la app el sonido que manda al control. Déjalo en «Audio de Windows (recomendado)»: así suena en el "
    "control todo lo que se escucha en el PC.": (
        "Where the app takes the sound it sends to the controller. Leave it on “Windows audio (recommended)” so "
        "everything you hear on the PC plays on the controller.",
        "De onde o app pega o som que manda ao controle. Deixe em «Áudio do Windows (recomendado)»: assim tudo o que "
        "se ouve no PC toca no controle.",
        "D’où l’application prend le son envoyé à la manette. Laissez « Son de Windows (recommandé) » : tout ce qui "
        "s’entend sur le PC sort de la manette.",
        "Woher die App den Ton für den Controller nimmt. Lass „Windows-Audio (empfohlen)“: Dann kommt alles, was am "
        "PC zu hören ist, aus dem Controller.",
        "Da dove l’app prende il suono da inviare al controller. Lascia «Audio di Windows (consigliato)»: così tutto "
        "quello che si sente sul PC suona nel controller.",
        "コントローラーに送る音をどこから取るか。「Windows のオーディオ（推奨）」のままにすると、PC で聞こえる"
        "音がすべてコントローラーから出ます。",
        "应用从哪里获取发送到手柄的声音。保持“Windows 音频（推荐）”：电脑上能听到的声音都会从手柄播放。",
        "앱이 컨트롤러로 보낼 소리를 어디서 가져올지 정합니다. ‘Windows 오디오(권장)’로 두면 PC에서 들리는 모든 "
        "소리가 컨트롤러에서 납니다.",
        "Откуда приложение берёт звук для геймпада. Оставьте «Звук Windows (рекомендуется)»: тогда всё, что слышно на "
        "ПК, будет звучать в геймпаде.",
        "แอปจะเอาเสียงที่ส่งไปจอยมาจากไหน ให้ตั้งเป็น «เสียงของ Windows (แนะนำ)» แล้วทุกเสียงในพีซีจะออกที่จอย",
        "Varifrån appen tar ljudet den skickar till handkontrollen. Låt det stå på ”Windows-ljud (rekommenderas)” så "
        "spelas allt som hörs på datorn i handkontrollen.",
        "Skąd aplikacja bierze dźwięk wysyłany do kontrolera. Zostaw „Dźwięk Windows (zalecane)”: wtedy wszystko, co "
        "słychać na komputerze, gra w kontrolerze.",
        "Uygulamanın kumandaya gönderdiği sesi nereden aldığı. «Windows sesi (önerilen)» olarak bırakın: bilgisayarda "
        "duyulan her şey kumandadan çalar."),
    "Cuánto se amplifica el sonido antes de mandarlo al control. Si a volumen alto se escucha distorsionado o "
    "«reventado», bájala. No es el volumen: para eso usa Volumen, más arriba.": (
        "How much the sound is amplified before it’s sent to the controller. If it sounds distorted at high volume, "
        "lower it. It isn’t the volume: for that use Volume, above.",
        "Quanto o som é amplificado antes de ir para o controle. Se em volume alto soar distorcido ou «estourado», "
        "abaixe. Não é o volume: para isso use Volume, mais acima.",
        "De combien le son est amplifié avant d’être envoyé à la manette. S’il sature à volume élevé, baissez-le. Ce "
        "n’est pas le volume : pour cela, utilisez Volume, plus haut.",
        "Wie stark der Ton verstärkt wird, bevor er an den Controller geht. Klingt er bei hoher Lautstärke verzerrt, "
        "senke ihn. Das ist nicht die Lautstärke: dafür gibt es Lautstärke weiter oben.",
        "Quanto viene amplificato il suono prima di inviarlo al controller. Se a volume alto si sente distorto, "
        "abbassalo. Non è il volume: per quello usa Volume, più in alto.",
        "コントローラーに送る前に音をどれだけ増幅するか。大きな音量で音が割れる場合は下げてください。音量では"
        "ありません。音量は上の「音量」で調整します。",
        "声音发送到手柄前放大多少。如果音量大时声音失真或“爆音”，请调低。这不是音量：音量请用上方的“音量”。",
        "컨트롤러로 보내기 전에 소리를 얼마나 키울지 정합니다. 큰 볼륨에서 소리가 찢어지면 낮추세요. 볼륨이 "
        "아닙니다. 볼륨은 위의 ‘볼륨’을 쓰세요.",
        "Насколько усиливается звук перед отправкой на геймпад. Если на большой громкости звук искажается, уменьшите. "
        "Это не громкость: для неё есть «Громкость» выше.",
        "เสียงถูกขยายมากแค่ไหนก่อนส่งไปจอย ถ้าเปิดดังแล้วเสียงแตก ให้ลดลง นี่ไม่ใช่ระดับเสียง: ใช้ «ระดับเสียง» ด้านบน",
        "Hur mycket ljudet förstärks innan det skickas till handkontrollen. Om det låter förvrängt på hög volym, sänk "
        "den. Det är inte volymen: använd Volym längre upp.",
        "Jak bardzo dźwięk jest wzmacniany przed wysłaniem do kontrolera. Jeśli przy dużej głośności brzmi "
        "zniekształcony, zmniejsz. To nie głośność: do tego służy Głośność wyżej.",
        "Ses kumandaya gönderilmeden önce ne kadar yükseltilir. Yüksek seste bozuk geliyorsa azaltın. Bu ses düzeyi "
        "değildir: onun için yukarıdaki Ses düzeyi'ni kullanın."),
    "Cambia el nombre con el que aparece en Windows la salida de sonido de la app, para reconocerla fácil en la lista "
    "de dispositivos de sonido.": (
        "Changes the name the app’s sound output has in Windows, so it’s easy to spot in the list of sound devices.",
        "Muda o nome com que a saída de som do app aparece no Windows, para reconhecê-la fácil na lista de "
        "dispositivos de som.",
        "Change le nom de la sortie son de l’application dans Windows, pour la repérer facilement dans la liste des "
        "périphériques audio.",
        "Ändert den Namen der Tonausgabe der App in Windows, damit du sie in der Liste der Audiogeräte leicht findest.",
        "Cambia il nome con cui l’uscita audio dell’app appare in Windows, per riconoscerla facilmente nell’elenco "
        "dei dispositivi audio.",
        "Windows に表示されるアプリの音声出力の名前を変えて、サウンドデバイスの一覧で見つけやすくします。",
        "更改应用的声音输出在 Windows 中显示的名称，方便在声音设备列表中找到。",
        "Windows에 표시되는 앱 사운드 출력의 이름을 바꿔 사운드 장치 목록에서 쉽게 찾을 수 있게 합니다.",
        "Меняет название звукового выхода приложения в Windows, чтобы его было легко найти в списке устройств.",
        "เปลี่ยนชื่อเอาต์พุตเสียงของแอปที่แสดงใน Windows เพื่อให้หาเจอง่ายในรายการอุปกรณ์เสียง",
        "Ändrar namnet på appens ljudutgång i Windows så att den är lätt att hitta i listan över ljudenheter.",
        "Zmienia nazwę wyjścia dźwięku aplikacji w Windows, by łatwo je znaleźć na liście urządzeń dźwiękowych.",
        "Uygulamanın ses çıkışının Windows'taki adını değiştirir; ses aygıtları listesinde kolayca bulursunuz."),
    "Qué tan fuerte se enciende la barra de luz del control. Menos brillo gasta menos batería; 0 la apaga.": (
        "How bright the controller’s light bar is. Less brightness uses less battery; 0 turns it off.",
        "Quão forte acende a barra de luz do controle. Menos brilho gasta menos bateria; 0 apaga.",
        "Intensité de la barre lumineuse de la manette. Moins de luminosité consomme moins de batterie ; 0 l’éteint.",
        "Wie hell die Lichtleiste des Controllers leuchtet. Weniger Helligkeit spart Akku; 0 schaltet sie aus.",
        "Quanto si accende la barra luminosa del controller. Meno luminosità consuma meno batteria; 0 la spegne.",
        "コントローラーのライトバーの明るさ。暗いほどバッテリーが長持ちします。0 で消灯。",
        "手柄灯条的亮度。亮度越低越省电；0 为关闭。",
        "컨트롤러 라이트 바의 밝기입니다. 어두울수록 배터리를 덜 씁니다. 0이면 꺼집니다.",
        "Яркость световой панели геймпада. Меньше яркость — меньше расход батареи; 0 выключает.",
        "ความสว่างของแถบไฟบนจอย สว่างน้อยจะประหยัดแบต 0 คือปิด",
        "Hur starkt handkontrollens ljusfält lyser. Lägre ljusstyrka drar mindre batteri; 0 stänger av.",
        "Jak mocno świeci pasek światła kontrolera. Mniejsza jasność zużywa mniej baterii; 0 go wyłącza.",
        "Kumandanın ışık çubuğunun ne kadar parlak yanacağı. Daha az parlaklık daha az pil harcar; 0 kapatır."),
    "El color de la luz te dice por dónde sale el sonido: uno para el parlante y otro para los audífonos. Con la "
    "batería baja se pone roja.": (
        "The light color tells you where the sound comes out: one for the speaker and one for headphones. It turns "
        "red when the battery is low.",
        "A cor da luz mostra por onde sai o som: uma para o alto-falante e outra para os fones. Com a bateria fraca "
        "fica vermelha.",
        "La couleur de la lumière indique par où sort le son : une pour le haut-parleur, une pour les écouteurs. "
        "Elle passe au rouge quand la batterie est faible.",
        "Die Lichtfarbe zeigt, wo der Ton herauskommt: eine für den Lautsprecher, eine für Kopfhörer. Bei schwachem "
        "Akku wird sie rot.",
        "Il colore della luce indica da dove esce il suono: uno per l’altoparlante e uno per le cuffie. Con la "
        "batteria scarica diventa rossa.",
        "ライトの色で音の出どころがわかります（スピーカー用とヘッドホン用）。バッテリーが少ないと赤になります。",
        "灯光颜色表示声音从哪里出来：扬声器一种、耳机一种。电量低时变红。",
        "라이트 색으로 소리가 어디서 나는지 알 수 있습니다(스피커용, 헤드폰용). 배터리가 부족하면 빨간색이 됩니다.",
        "Цвет подсветки показывает, откуда идёт звук: один для динамика, другой для наушников. При низком заряде "
        "становится красным.",
        "สีไฟบอกว่าเสียงออกทางไหน: สีหนึ่งสำหรับลำโพง อีกสีสำหรับหูฟัง เมื่อแบตใกล้หมดจะเป็นสีแดง",
        "Ljusets färg visar var ljudet kommer ut: en för högtalaren och en för hörlurar. Vid lågt batteri blir det rött.",
        "Kolor światła pokazuje, skąd leci dźwięk: jeden dla głośnika, drugi dla słuchawek. Przy słabej baterii "
        "robi się czerwony.",
        "Işığın rengi sesin nereden çıktığını gösterir: biri hoparlör, biri kulaklık için. Pil azalınca kırmızı olur."),
    "Abre la app sola al encender el PC, para que el control suene desde el principio y los juegos ya abran con el "
    "sonido en el control.": (
        "Opens the app by itself when the PC starts, so the controller plays sound from the start and games open with "
        "the sound already on the controller.",
        "Abre o app sozinho ao ligar o PC, para o controle tocar desde o início e os jogos já abrirem com o som no "
        "controle.",
        "Ouvre l’application au démarrage du PC : la manette joue le son dès le début et les jeux s’ouvrent avec le "
        "son déjà sur la manette.",
        "Startet die App mit dem PC, damit der Controller von Anfang an klingt und Spiele schon mit Ton am Controller "
        "starten.",
        "Apre l’app da sola all’avvio del PC, così il controller suona da subito e i giochi si aprono con l’audio già "
        "sul controller.",
        "PC の起動時にアプリを自動で開きます。最初からコントローラーで音が鳴り、ゲームも最初から音がコントローラー"
        "に出ます。",
        "开机时自动打开应用，手柄从一开始就有声音，游戏打开时声音也已在手柄上。",
        "PC를 켤 때 앱이 자동으로 열립니다. 처음부터 컨트롤러에서 소리가 나고, 게임도 소리가 컨트롤러로 나온 채로 "
        "시작됩니다.",
        "Открывает приложение при запуске ПК: геймпад звучит с самого начала, и игры сразу запускаются со звуком на "
        "геймпаде.",
        "เปิดแอปเองเมื่อเปิดพีซี จอยจะมีเสียงตั้งแต่แรก และเกมจะเปิดพร้อมเสียงที่จอยเลย",
        "Öppnar appen själv när datorn startar, så handkontrollen låter från början och spel öppnas med ljudet redan "
        "i handkontrollen.",
        "Otwiera aplikację przy starcie komputera: kontroler gra od początku, a gry uruchamiają się z dźwiękiem już w "
        "kontrolerze.",
        "Bilgisayar açılınca uygulamayı kendiliğinden açar; kumanda baştan ses verir ve oyunlar ses kumandadayken "
        "açılır."),
    "Mensajes de Windows en la esquina de la pantalla cuando pasa algo con el control, por ejemplo cuando se conecta "
    "o cambia la salida de sonido.": (
        "Windows messages in the corner of the screen when something happens with the controller, for example when "
        "it connects or the sound output changes.",
        "Mensagens do Windows no canto da tela quando algo acontece com o controle, por exemplo ao conectar ou mudar "
        "a saída de som.",
        "Messages de Windows dans le coin de l’écran quand il se passe quelque chose avec la manette, par exemple à "
        "la connexion ou au changement de sortie son.",
        "Windows-Meldungen in der Bildschirmecke, wenn etwas mit dem Controller passiert, z. B. beim Verbinden oder "
        "wenn sich die Tonausgabe ändert.",
        "Messaggi di Windows nell’angolo dello schermo quando succede qualcosa al controller, per esempio quando si "
        "connette o cambia l’uscita audio.",
        "コントローラーに何か起きたとき（接続、音声出力の切り替えなど）に、画面の隅に Windows の通知を出します。",
        "手柄有变化时（例如连接或声音输出改变）在屏幕角落显示 Windows 通知。",
        "컨트롤러에 무슨 일이 생기면(예: 연결되거나 소리 출력이 바뀔 때) 화면 모서리에 Windows 알림을 띄웁니다.",
        "Сообщения Windows в углу экрана, когда что-то происходит с геймпадом, например при подключении или смене "
        "вывода звука.",
        "ข้อความของ Windows ที่มุมจอเมื่อมีอะไรเกิดขึ้นกับจอย เช่น ตอนเชื่อมต่อหรือเปลี่ยนช่องเสียง",
        "Windows-meddelanden i skärmhörnet när något händer med handkontrollen, till exempel när den ansluts eller "
        "ljudutgången ändras.",
        "Powiadomienia Windows w rogu ekranu, gdy coś dzieje się z kontrolerem, np. po połączeniu lub zmianie wyjścia "
        "dźwięku.",
        "Kumandada bir şey olduğunda (örneğin bağlandığında veya ses çıkışı değiştiğinde) ekranın köşesinde Windows "
        "bildirimi."),
    "Un cartel semitransparente en una esquina de la pantalla mientras el audio o el micrófono están silenciados, "
    "para que no se te olvide.": (
        "A semi-transparent sign in a corner of the screen while audio or the microphone is muted, so you don’t "
        "forget.",
        "Um aviso semitransparente num canto da tela enquanto o áudio ou o microfone estão silenciados, para você não "
        "esquecer.",
        "Un panneau semi-transparent dans un coin de l’écran tant que le son ou le micro est coupé, pour ne pas "
        "l’oublier.",
        "Ein halbtransparentes Schild in einer Bildschirmecke, solange Ton oder Mikrofon stumm sind, damit du es nicht "
        "vergisst.",
        "Un cartello semitrasparente in un angolo dello schermo mentre audio o microfono sono disattivati, per non "
        "dimenticartelo.",
        "音声やマイクをミュートしている間、画面の隅に半透明の表示を出して、忘れないようにします。",
        "音频或麦克风静音时，在屏幕角落显示半透明提示，免得忘记。",
        "오디오나 마이크가 음소거된 동안 화면 모서리에 반투명 표시를 띄워 잊지 않게 합니다.",
        "Полупрозрачная табличка в углу экрана, пока звук или микрофон выключены, чтобы вы не забыли.",
        "ป้ายโปร่งแสงที่มุมจอระหว่างปิดเสียงหรือปิดไมค์ เพื่อไม่ให้ลืม",
        "En halvgenomskinlig skylt i ett skärmhörn medan ljud eller mikrofon är avstängda, så att du inte glömmer.",
        "Półprzezroczysta plakietka w rogu ekranu, gdy dźwięk lub mikrofon są wyciszone, żebyś nie zapomniał.",
        "Ses veya mikrofon kapalıyken ekranın köşesinde yarı saydam bir uyarı, unutmamanız için."),
    "Hecho para un DualShock 4 original y un solo control. Con controles alternativos u OEM puede no funcionar.": (
        "Made for a genuine DualShock 4 and a single controller. With third-party or OEM controllers it may not work.",
        "Feito para um DualShock 4 original e um só controle. Com controles alternativos ou OEM pode não funcionar.",
        "Conçu pour une DualShock 4 officielle et une seule manette. Avec des manettes alternatives ou OEM, cela peut "
        "ne pas fonctionner.",
        "Gemacht für einen originalen DualShock 4 und einen einzigen Controller. Mit Dritt- oder OEM-Controllern geht "
        "es eventuell nicht.",
        "Pensato per un DualShock 4 originale e un solo controller. Con controller alternativi o OEM potrebbe non "
        "funzionare.",
        "純正の DualShock 4 を 1 台で使う前提で作られています。互換品や OEM のコントローラーでは動かないことがあります。",
        "专为一个原装 DualShock 4 设计。使用第三方或 OEM 手柄可能无法正常工作。",
        "정품 DualShock 4 한 대용으로 만들어졌습니다. 호환품이나 OEM 컨트롤러에서는 작동하지 않을 수 있습니다.",
        "Сделано для одного оригинального DualShock 4. С альтернативными или OEM-геймпадами может не работать.",
        "ทำมาสำหรับ DualShock 4 ของแท้ 1 ตัว ถ้าใช้จอยทางเลือกหรือ OEM อาจใช้งานไม่ได้",
        "Gjord för en äkta DualShock 4 och en enda handkontroll. Med alternativa eller OEM-handkontroller kanske det "
        "inte fungerar.",
        "Stworzone dla jednego oryginalnego DualShock 4. Z zamiennikami lub kontrolerami OEM może nie działać.",
        "Tek bir orijinal DualShock 4 için yapıldı. Alternatif veya OEM kumandalarla çalışmayabilir."),
    "¿Encontraste un error o tienes una sugerencia? Escribe a:": (
        "Found a bug or have a suggestion? Write to:", "Encontrou um erro ou tem uma sugestão? Escreva para:",
        "Un bug ou une suggestion ? Écrivez à :", "Einen Fehler gefunden oder einen Vorschlag? Schreib an:",
        "Hai trovato un errore o hai un suggerimento? Scrivi a:", "不具合やご提案はこちらへ:",
        "发现错误或有建议？请写信到：", "버그를 찾았거나 제안이 있나요? 여기로 보내 주세요:",
        "Нашли ошибку или есть предложение? Пишите на:", "เจอบั๊กหรือมีข้อเสนอแนะ? เขียนมาที่:",
        "Hittat ett fel eller har ett förslag? Skriv till:", "Znalazłeś błąd lub masz sugestię? Napisz na:",
        "Hata mı buldunuz ya da öneriniz mi var? Şu adrese yazın:"),
    "Abre tu programa de correo. Si mandas un error, cuenta qué pasó y adjunta el registro (clic derecho en el ícono "
    "> Ver registro).": (
        "Opens your email app. If you report a bug, say what happened and attach the log (right-click the icon > "
        "View log).",
        "Abre seu programa de e-mail. Se for um erro, conte o que aconteceu e anexe o registro (clique direito no "
        "ícone > Ver registro).",
        "Ouvre votre messagerie. Pour un bug, décrivez ce qui s’est passé et joignez le journal (clic droit sur "
        "l’icône > Voir le journal).",
        "Öffnet dein E-Mail-Programm. Bei einem Fehler beschreib, was passiert ist, und hänge das Protokoll an "
        "(Rechtsklick aufs Symbol > Protokoll anzeigen).",
        "Apre il tuo programma di posta. Se segnali un errore, racconta cosa è successo e allega il registro (clic "
        "destro sull’icona > Mostra registro).",
        "メールアプリが開きます。不具合の場合は、何が起きたかを書き、ログを添付してください（アイコンを右クリック "
        "> ログを表示）。",
        "打开你的邮件程序。报告错误时，请说明发生了什么并附上日志（右键单击图标 > 查看日志）。",
        "메일 앱이 열립니다. 버그라면 무슨 일이 있었는지 쓰고 로그를 첨부해 주세요(아이콘 오른쪽 클릭 > 로그 보기).",
        "Откроется почтовая программа. Если сообщаете об ошибке, опишите, что случилось, и приложите журнал (правый "
        "щелчок по значку > Открыть журнал).",
        "เปิดโปรแกรมอีเมล ถ้าแจ้งบั๊ก ให้เล่าว่าเกิดอะไรขึ้นและแนบไฟล์บันทึก (คลิกขวาที่ไอคอน > ดูบันทึก)",
        "Öppnar ditt e-postprogram. Om du rapporterar ett fel, berätta vad som hände och bifoga loggen (högerklicka "
        "på ikonen > Visa logg).",
        "Otwiera program pocztowy. Zgłaszając błąd, opisz, co się stało, i dołącz dziennik (prawy przycisk na ikonie "
        "> Pokaż dziennik).",
        "E-posta uygulamanızı açar. Hata bildiriyorsanız ne olduğunu yazın ve günlüğü ekleyin (simgeye sağ tık > "
        "Günlüğü göster)."),
    "Copiar": ("Copy", "Copiar", "Copier", "Kopieren", "Copia", "コピー", "复制", "복사", "Копировать", "คัดลอก",
               "Kopiera", "Kopiuj", "Kopyala"),
    "Copiado.": ("Copied.", "Copiado.", "Copié.", "Kopiert.", "Copiato.", "コピーしました。", "已复制。", "복사했습니다.",
                 "Скопировано.", "คัดลอกแล้ว", "Kopierat.", "Skopiowano.", "Kopyalandı."),
    "Código libre bajo la licencia MIT: puedes usarlo, cambiarlo y compartirlo, manteniendo el nombre del autor.": (
        "Open source under the MIT license: you can use, change and share it, keeping the author’s name.",
        "Código aberto sob a licença MIT: você pode usar, alterar e compartilhar, mantendo o nome do autor.",
        "Logiciel libre sous licence MIT : vous pouvez l’utiliser, le modifier et le partager en gardant le nom de "
        "l’auteur.",
        "Freie Software unter der MIT-Lizenz: Du darfst sie nutzen, ändern und teilen, wenn der Name des Autors "
        "erhalten bleibt.",
        "Codice libero con licenza MIT: puoi usarlo, modificarlo e condividerlo, mantenendo il nome dell’autore.",
        "MIT ライセンスのオープンソースです。作者名を残せば、自由に使用・改変・共有できます。",
        "采用 MIT 许可证的开源软件：保留作者姓名即可自由使用、修改和分享。",
        "MIT 라이선스의 오픈 소스입니다. 작성자 이름을 유지하면 자유롭게 사용, 수정, 공유할 수 있습니다.",
        "Открытый код под лицензией MIT: можно использовать, изменять и распространять, сохраняя имя автора.",
        "โอเพนซอร์สภายใต้สัญญาอนุญาต MIT: ใช้ แก้ไข และแชร์ได้ โดยคงชื่อผู้สร้างไว้",
        "Öppen källkod under MIT-licensen: du får använda, ändra och dela den om upphovsmannens namn finns kvar.",
        "Otwarty kod na licencji MIT: możesz go używać, zmieniać i udostępniać, zachowując nazwisko autora.",
        "MIT lisansıyla açık kaynak: yazarın adını koruyarak kullanabilir, değiştirebilir ve paylaşabilirsiniz."),
}
