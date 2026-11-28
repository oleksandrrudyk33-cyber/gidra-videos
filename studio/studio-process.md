# Студія «Саша й Настя»: як працює (обрано 24.11.2026, варіант А)

1. Олександр пише в чаті проєкту запит, напр. «5 тем про зиму».
2. Claude пропонує 5–8 тем у форматі серії (див. sasha-nastya-format.md): назва, гачок 0–3 с, точна цифра, задум ескалації. Олександр відповідає номерами.
3. На кожну вибрану тему окрема гілка (thread) «Зробити мультик: <тема>»:
   факти (укр/англ джерела) → сценарій → Edge TTS (uk-UA-OstapNeural / uk-UA-PolinaNeural, з --proxy "$HTTPS_PROXY") → skia-python кадри → музика/ефекти −14 LUFS → ffmpeg → контактний аркуш → mp4.
   **Рушій (з 28.11.2026):** епізоди збираються спільними модулями /mnt/project-files/format/engine (анімація) і /mnt/project-files/format/voice (озвучка); опис і приклади в README.md рушія (у репо studio/README.md). Не копіювати render.py з попереднього епізоду цілком: брати лише декорації/реквізит, а ляльки, рот, кліпання, камеру, субтитри, переходи брати з engine.
   Збірка: `PYTHONPATH=/mnt/project-files/format bash /mnt/project-files/format/build.sh out.mp4 --tts --tune --asr`.
   **Озвучка (обов'язково, з 24.11.2026, бо Олександр скаржився на вимову):**
   - Темп: Саша й Настя rate="+3%", Мордочка rate="-5%" pitch="-14Hz". tts.py сам сповільнює репліку, якщо вона швидша за 7 складів/с. Якщо ролик довший за 75 с, краще скоротити текст.
   - Числа писати словами; репліки короткі, з комами там, де потрібна пауза.
   - Знаки наголосу (U+0301) лише точково; stress.guard сам знімає небезпечні (на ї, перед «-ть/-ць»).
   - tts.py → tune.py → polish.py → asr_check.py (робить build.sh). У asr_report.txt дивитися clean WER, рядки КРИТИЧНО (голос сказав «м'який знак») і ШВИДКО; raw WER лише для порівняння зі старими збірками.
   - Нові слова з наголосом додавати в format/voice/stress_uk.txt.
   Сценарій, джерела й mp4 кладе в /mnt/project-files/videos/<id>/ і показує Олександру на перегляд.
4. Тільки після явного «публікуємо» від Олександра: mp4 у videos/ репо + запис у videos/index.json (підписи tiktok/youtube/instagram), Instagram Reel одразу, TikTok і YouTube Shorts за розкладом через Metricool, з мітками ШІ-контенту.

Середовище: speech.platform.bing.com і Hugging Face (Whisper для перевірки) дозволено; pip install faster-whisper (модель medium); setup script ставить libegl1, libgl1, ffmpeg, edge-tts, skia-python.
