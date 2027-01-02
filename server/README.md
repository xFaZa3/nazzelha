# خادم نزّلها

تحتاج VPS بنظام Ubuntu، والمنفذان 80 و443 مفتوحان.

## التشغيل

```bash
curl -fsSL https://get.docker.com | sh
git clone https://github.com/xFaZa3/nazzelha.git && cd nazzelha/server
IP=$(curl -4 -s ifconfig.me)
printf 'DOMAIN=%s.sslip.io\nAPI_KEY=%s\nALLOW_TUNNEL=0\n' "${IP//./-}" "$(openssl rand -hex 24)" > .env
echo '{}' > cookies/cobalt.json
docker compose up -d --build
cat .env
```

## ربط التطبيق

في `config.json` بأصل المستودع اكتب `"server_url": "https://DOMAIN"`.
المستودع عام، فلا تكتب المفتاح فيه: اكتبه في التطبيق من «الإعدادات».

## اختبار

```bash
source .env
curl -s https://$DOMAIN/extract -H "X-Api-Key: $API_KEY" -d '{"url":"رابط ريل"}'
docker compose logs --tail 50 api cobalt
```

## التحديث اليومي

```bash
(crontab -l 2>/dev/null; echo "0 4 * * * cd $PWD && git pull -q; docker compose pull -q; docker compose build -q --pull --no-cache api; docker compose up -d") | crontab -
```

## تجديد الكوكيز

استعمل حسابًا ثانويًا، فقد يُقيَّد.

1. سجّل الدخول في متصفح على الحاسوب، وافتح أدوات المطور ← Application ← Cookies.
2. لمحرك cobalt عدّل `cookies/cobalt.json`:

```json
{ "instagram": ["sessionid=...; ds_user_id=...; csrftoken=..."],
  "youtube": ["اسم=قيمة; اسم=قيمة"] }
```

3. لاحتياطي yt-dlp صدّر ملفًا بصيغة Netscape وسمّه `cookies/cookies.txt`.
4. ثم `docker compose restart`.

## يوتيوب وإثبات الروبوت (PO token)

```bash
sed -i 's/ALLOW_TUNNEL=0/ALLOW_TUNNEL=1/' .env
echo 'YOUTUBE_SESSION_SERVER=http://yt-session:8080/' >> .env
docker compose --profile youtube up -d
```

ثم أضف `"server_youtube": "1"` في `config.json`.
فيديو يوتيوب سيمر حينها عبر الخادم ويستهلك من باقته، لأن الرابط المباشر لا يعمل إلا من العنوان الذي استخرجه.
