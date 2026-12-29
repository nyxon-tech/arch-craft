<div dir="rtl">

<p align="center">
  <img src="./assets/readme/hero.webp" width="100%" alt="arch-craft: ساختمان را یک بار توصیف کنید و پلان، برش، فایل اتوکد، رندر و فیلم بگیرید.">
</p>

<p align="center"><a href="./README.md">English</a> · <b>فارسی</b></p>

# <span dir="ltr">arch-craft</span>، مهارت نقشه‌کشی و ارائه‌ی معماری

**مهارتی که با آن ایجنت هوش مصنوعی شما ساختمان را می‌کشد و ارائه می‌کند.** ساختمان را توصیف کنید، یا PDF، عکس یا اسکیس پلان را بفرستید. ایجنت یک فایل داده بر حسب متر می‌نویسد و همه‌ی خروجی‌ها از همان ساخته می‌شوند:

- پلان مبلمان، پلان آکس‌بندی و پلان ستون‌گذاری
- جدول برنامه‌ی فیزیکی: طبقه، تعداد و مساحت خالص هر فضا، به‌صورت PDF و اکسل
- برش، نما و سایت پلان در شیت‌های A3 تا A0 با کادر مشخصات
- برای هر شیت یک فایل DXF لایه‌بندی‌شده برای اتوکد
- رندر روز و غروب، و فیلم گردش در ساختمان با زیرنویس
- مدل GLB و OBJ برای بلندر و 3ds Max
- یک شیت ارائه‌ی A2

به فارسی و انگلیسی کار می‌کند و پیش از ترسیم، رمپ، پله، در، ستون و ترازها را کنترل می‌کند.

<table>
  <tr>
    <td width="50%"><img src="./assets/readme/plan.webp" alt="شیت پلان همکف با آکس، اندازه، مبلمان، نام و مساحت فضاها"></td>
    <td width="50%"><img src="./assets/readme/columns.webp" alt="شیت پلان ستون‌گذاری با جدول تیپ ستون‌ها"></td>
  </tr>
  <tr>
    <td><img src="./assets/readme/view-street.webp" alt="رندر روز یک کتابخانه‌ی دوطبقه‌ی سنگی با پله و رمپ"></td>
    <td><img src="./assets/readme/view-reading-room.webp" alt="رندر سالن مطالعه با میزهای چوبی، چراغ‌های برنجی و پنجره‌ی مشبک"></td>
  </tr>
</table>

هرچه در این صفحه می‌بینید از [یک فایل](./examples/book-house/project.json) ساخته شده و هیچ تصویری کار مولد تصویر نیست. [فیلم نمونه](./examples/book-house/film.mp4) (۴۴ ثانیه)، [شیت‌ها](./examples/book-house/sheets.pdf)، [برنامه‌ی فیزیکی](./examples/book-house/program.pdf) و [شیت ارائه](./examples/book-house/board.pdf) را هم ببینید.

## نصب

**در Claude Code** به‌صورت پلاگین:

<div dir="ltr">

```text
/plugin marketplace add nyxon-tech/arch-craft
/plugin install arch-craft@nyxon-arch
```

</div>

**در ایجنت‌های دیگر** با ابزار [<code dir="ltr">skills</code>](https://github.com/vercel-labs/skills):

<div dir="ltr">

```bash
npx skills add nyxon-tech/arch-craft
```

</div>

**دستی**: پوشه‌ی <code dir="ltr">skills/arch-craft</code> را در پوشه‌ی مهارت‌های ایجنت کپی کنید، برای نمونه <code dir="ltr">~/.claude/skills/arch-craft</code>.

بعد یک گفت‌وگوی تازه باز کنید. ایجنت بار اول اجازه می‌گیرد تا چهار بسته‌ی پایتون (<code dir="ltr">shapely</code>، <code dir="ltr">ezdxf</code>، <code dir="ltr">pypdf</code> و <code dir="ltr">openpyxl</code>) و دو بسته‌ی npm (<code dir="ltr">three</code> و <code dir="ltr">mp4-muxer</code>) را نصب کند.

پایتون ۳٫۱۰ یا تازه‌تر، Node.js ۲۲ یا تازه‌تر و کروم یا Edge لازم است. به اتوکد، بلندر، ffmpeg و کلید API نیازی نیست.

## چه چیزی بفرستید

> این سه پلان را جدا جدا آکس‌بندی و ستون‌گذاری کن، اسکلت فلزی. بعد یک فیلم از فضای داخلی بساز. دانشجو: …، استاد: …، فارسی، A2.

هرچه از این فهرست را همان اول بفرستید، سؤال کمتری می‌پرسد:

1. پلان، با مقیاس یا یک اندازه‌ی معلوم
2. تراز طبقه‌ها یا یک برش
3. جهت شمال و سمت ورودی
4. اسکلت فلزی یا بتنی، اگر ستون‌گذاری می‌خواهید
5. نام‌های کادر مشخصات، زبان و اندازه‌ی کاغذ
6. خروجی‌هایی که می‌خواهید: پلان، برنامه‌ی فیزیکی، ستون‌گذاری، شیت ارائه، رندر، فیلم، فایل اتوکد و سه‌بعدی
7. نمونه، اگر نتیجه باید شبیه آن باشد

نمونه‌ی درخواست‌ها و روند کار در [راهنمای فارسی](./docs/GUIDE.fa.md) است.

اگر فقط ایده دارید، اندازه‌ی زمین و فهرست فضاها را بگویید. ایجنت پلان پیشنهاد می‌دهد.

## چطور کار می‌کند

| مرحله | دستور | نتیجه |
| --- | --- | --- |
| خواندن PDF اتوکد | <code dir="ltr">pdfvec.py plan.pdf --scale 200</code> | خط‌های واقعی بر حسب متر |
| کنترل | <code dir="ltr">arch.py check project.json</code> | خطاها و هشدارها با محل هرکدام |
| آکس و ستون | <code dir="ltr">arch.py suggest project.json --write</code> | شبکه‌ی پیشنهادی و ستون‌های روی هم |
| شیت‌ها | <code dir="ltr">arch.py sheets project.json</code> | PDF، پیش‌نمایش و DXF هر شیت |
| برنامه‌ی فیزیکی | <code dir="ltr">arch.py program project.json</code> | تعداد و مساحت خالص فضاها، PDF و اکسل |
| تصویرها | <code dir="ltr">studio.mjs views project.json</code> | رندر دوربین‌های تعریف‌شده |
| فیلم | <code dir="ltr">studio.mjs film project.json</code> | MP4 با تیتراژ و زیرنویس |
| مدل | <code dir="ltr">studio.mjs export project.json</code> | GLB، OBJ و بافت‌ها |
| شیت ارائه | <code dir="ltr">arch.py board project.json</code> | PDF در اندازه‌ی A2 |

این‌ها را ایجنت خودش اجرا می‌کند؛ دستی هم کار می‌کنند. شرح قالب فایل در [<code dir="ltr">project-format.md</code>](./skills/arch-craft/references/project-format.md) است.

## محدودیت‌ها

- **محاسبه‌ی سازه نیست.** جای ستون‌ها بر پایه‌ی عرف معماری است و مقطع‌ها پیشنهادی‌اند. مهندس سازه باید آن‌ها را محاسبه کند.
- **نقشه‌ی پروانه نیست.** ضوابط پیش‌فرض از منابع واسطه گردآوری شده‌اند. آن‌ها را با مقررات ملی ساختمان و ضوابط شهرداری مقایسه کنید؛ عددها در فایل پروژه قابل تغییرند.
- **فایل DWG و MAX مستقیم نمی‌سازد.** اتوکد فایل DXF را باز می‌کند و به DWG ذخیره می‌کند. 3ds Max فایل OBJ را وارد می‌کند.
- **شکل‌ها.** دیوار صاف در هر زاویه و بام تخت پشتیبانی می‌شود. دیوار منحنی را با پاره‌خط‌های کوتاه بکشید. گنبد و سقف شیب‌دار پشتیبانی نمی‌شوند.
- **رندرها** تصویر معماری تمیز با نور نرم‌اند و عکس واقعی نیستند.
- **سیستم‌عامل.** روی ویندوز ۱۱ با کروم آزمایش شده است. مسیرهای مک و لینوکس نوشته شده‌اند ولی اجرا نشده‌اند.

گزارش آزمون‌ها [اینجا](./docs/TESTING.fa.md) است.

## کنار مهارت‌های دیگر

- [image-craft](https://github.com/nyxon-tech/image-craft) برای تصویرهای حال‌وهوا و پس‌زمینه‌ی شیت
- [nyxon-video-skill](https://github.com/nyxon-tech/nyxon-video-skill) برای موسیقی، تیتراژ و نسخه‌ی شبکه‌های اجتماعی فیلم

## سپاس

[three.js](https://threejs.org)، [mp4-muxer](https://github.com/Vanilagy/mp4-muxer)، [Shapely](https://shapely.readthedocs.io)، [ezdxf](https://ezdxf.mozman.at)، [pypdf](https://pypdf.readthedocs.io) و [openpyxl](https://openpyxl.readthedocs.io). فونت [وزیرمتن](https://github.com/rastikerdar/vazirmatn) با [مجوز OFL](./skills/arch-craft/assets/fonts/OFL.txt) همراه مهارت است.

## مجوز

[MIT](./LICENSE)

</div>
