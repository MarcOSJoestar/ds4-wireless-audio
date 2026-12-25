# Efectos de la luz del control. (en, pt, fr, de, it, ja, zh, ko, ru, th, sv, pl, tr)
T = {
    "Efecto:": ("Effect:", "Efeito:", "Effet :", "Effekt:", "Effetto:", "エフェクト:", "效果：", "효과:", "Эффект:",
                "เอฟเฟกต์:", "Effekt:", "Efekt:", "Efekt:"),
    "Fija (recomendado)": ("Steady (recommended)", "Fixa (recomendado)", "Fixe (recommandé)", "Dauerlicht (empfohlen)",
                           "Fissa (consigliato)", "点灯（推奨）", "常亮（推荐）", "고정(권장)", "Постоянный (рекомендуется)",
                           "ติดค้าง (แนะนำ)", "Fast (rekommenderas)", "Stałe (zalecane)", "Sabit (önerilen)"),
    "Respiración (sube y baja suave)": (
        "Breathing (fades in and out)", "Respiração (sobe e desce suave)", "Respiration (monte et descend en douceur)",
        "Atmen (sanft heller und dunkler)", "Respiro (sale e scende piano)", "呼吸（ゆっくり明暗）",
        "呼吸（缓慢明暗变化）", "숨쉬기(천천히 밝아졌다 어두워짐)", "Дыхание (плавно ярче и тусклее)",
        "หายใจ (สว่างขึ้นลงช้าๆ)", "Andning (tonar upp och ner)", "Oddychanie (łagodnie jaśnieje i ciemnieje)",
        "Nefes (yavaşça artar ve azalır)"),
    "Parpadeo lento": ("Slow blink", "Piscar lento", "Clignotement lent", "Langsames Blinken", "Lampeggio lento",
                       "ゆっくり点滅", "慢闪", "느린 깜빡임", "Медленное мигание", "กะพริบช้า", "Långsam blinkning",
                       "Wolne miganie", "Yavaş yanıp sönme"),
    "Parpadeo rápido": ("Fast blink", "Piscar rápido", "Clignotement rapide", "Schnelles Blinken", "Lampeggio rapido",
                        "速く点滅", "快闪", "빠른 깜빡임", "Быстрое мигание", "กะพริบเร็ว", "Snabb blinkning",
                        "Szybkie miganie", "Hızlı yanıp sönme"),
    "Arcoíris": ("Rainbow", "Arco-íris", "Arc-en-ciel", "Regenbogen", "Arcobaleno", "レインボー", "彩虹", "무지개",
                 "Радуга", "สีรุ้ง", "Regnbåge", "Tęcza", "Gökkuşağı"),
    "Cómo se enciende la luz: fija, respirando, parpadeando o cambiando de color. Con la batería baja vuelve a rojo "
    "fijo.": (
        "How the light shines: steady, breathing, blinking or changing color. With low battery it goes back to "
        "steady red.",
        "Como a luz acende: fixa, respirando, piscando ou mudando de cor. Com a bateria fraca volta ao vermelho fixo.",
        "Comment la lumière s’allume : fixe, en respiration, en clignotant ou en changeant de couleur. Batterie "
        "faible : retour au rouge fixe.",
        "Wie das Licht leuchtet: dauerhaft, atmend, blinkend oder mit Farbwechsel. Bei schwachem Akku wieder "
        "dauerhaft rot.",
        "Come si accende la luce: fissa, a respiro, lampeggiante o cambiando colore. Con la batteria scarica torna "
        "rossa fissa.",
        "ライトの光り方: 点灯、呼吸、点滅、色が変わる。バッテリーが少ないときは赤の点灯に戻ります。",
        "灯光的亮法：常亮、呼吸、闪烁或变换颜色。电量低时恢复为红色常亮。",
        "라이트가 켜지는 방식: 고정, 숨쉬기, 깜빡임, 색 바뀜. 배터리가 부족하면 빨간색 고정으로 돌아갑니다.",
        "Как светит подсветка: постоянно, «дыша», мигая или меняя цвет. При низком заряде снова горит красным.",
        "ไฟจะติดแบบไหน: ติดค้าง หายใจ กะพริบ หรือเปลี่ยนสี เมื่อแบตใกล้หมดจะกลับเป็นสีแดงติดค้าง",
        "Hur ljuset lyser: fast, andas, blinkar eller byter färg. Vid lågt batteri blir det fast rött igen.",
        "Jak świeci światło: stale, oddychając, migając lub zmieniając kolor. Przy słabej baterii wraca stała czerwień.",
        "Işığın nasıl yanacağı: sabit, nefes alır gibi, yanıp sönerek ya da renk değiştirerek. Pil azalınca sabit "
        "kırmızıya döner."),
    "Los efectos de luz le piden más trabajo al control: pueden gastar más batería, causar cortes en el audio y "
    "exigir más al hardware de la luz. Úsalos bajo tu responsabilidad.": (
        "Light effects make the controller work harder: they can use more battery, cause audio cuts and put more "
        "strain on the light hardware. Use them at your own risk.",
        "Os efeitos de luz exigem mais do controle: podem gastar mais bateria, causar cortes no áudio e forçar mais o "
        "hardware da luz. Use por sua conta e risco.",
        "Les effets lumineux sollicitent davantage la manette : ils peuvent consommer plus de batterie, provoquer des "
        "coupures du son et user davantage le matériel de la lumière. À utiliser à vos risques.",
        "Lichteffekte fordern den Controller stärker: Sie können mehr Akku verbrauchen, Tonaussetzer verursachen und "
        "die Licht-Hardware stärker beanspruchen. Nutzung auf eigene Gefahr.",
        "Gli effetti di luce fanno lavorare di più il controller: possono consumare più batteria, causare "
        "interruzioni audio e sollecitare di più l’hardware della luce. Usali a tuo rischio.",
        "ライトのエフェクトはコントローラーの負担が増えます。バッテリーの消費が増え、音が途切れたり、ライトの"
        "ハードウェアに負荷がかかったりすることがあります。自己責任でお使いください。",
        "灯光效果会加重手柄负担：可能更耗电、造成断音，并增加灯光硬件的负荷。使用风险自负。",
        "라이트 효과는 컨트롤러에 부담을 더 줍니다. 배터리를 더 쓰고, 소리가 끊기고, 라이트 하드웨어에 부담이 "
        "될 수 있습니다. 사용에 따른 책임은 본인에게 있습니다.",
        "Эффекты подсветки нагружают геймпад: они могут сильнее расходовать батарею, вызывать обрывы звука и "
        "сильнее нагружать подсветку. Используйте на свой страх и риск.",
        "เอฟเฟกต์ไฟทำให้จอยทำงานหนักขึ้น อาจกินแบตมากขึ้น ทำให้เสียงกระตุก และทำให้ฮาร์ดแวร์ไฟทำงานหนักขึ้น "
        "ใช้งานโดยรับความเสี่ยงเอง",
        "Ljuseffekter får handkontrollen att arbeta mer: de kan dra mer batteri, ge ljudavbrott och belasta "
        "ljushårdvaran mer. Använd på egen risk.",
        "Efekty świetlne bardziej obciążają kontroler: mogą zużywać więcej baterii, powodować przerwy w dźwięku i "
        "bardziej obciążać sprzęt światła. Używasz na własne ryzyko.",
        "Işık efektleri kumandayı daha çok çalıştırır: daha fazla pil harcayabilir, seste kesintiye yol açabilir ve "
        "ışık donanımını daha çok zorlayabilir. Kullanım sorumluluğu size aittir."),
    "Para apagarlo ahora, usa «Apagar el control» arriba a la derecha.": (
        "To turn it off now, use “Turn off the controller” at the top right.",
        "Para desligar agora, use «Desligar o controle» no canto superior direito.",
        "Pour l’éteindre maintenant, utilisez « Éteindre la manette » en haut à droite.",
        "Zum sofortigen Ausschalten oben rechts „Controller ausschalten“ verwenden.",
        "Per spegnerlo subito, usa «Spegni il controller» in alto a destra.",
        "今すぐ電源を切るには、右上の「コントローラーの電源を切る」を使います。",
        "要立即关闭，请使用右上角的“关闭手柄”。",
        "지금 끄려면 오른쪽 위의 «컨트롤러 끄기»를 사용하세요.",
        "Чтобы выключить сейчас, нажмите «Выключить геймпад» вверху справа.",
        "หากต้องการปิดตอนนี้ ใช้ «ปิดจอย» ที่มุมขวาบน",
        "Stäng av den nu med ”Stäng av handkontrollen” uppe till höger.",
        "Aby wyłączyć teraz, użyj „Wyłącz kontroler” w prawym górnym rogu.",
        "Şimdi kapatmak için sağ üstteki «Kumandayı kapat» düğmesini kullanın."),
}
