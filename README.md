# Task Manager

## תיאור הפרויקט

אפליקציית **Task Manager** – API פשוט לניהול משימות (task), בנוי ב-FastAPI, עם CI/CD מלא ופריסה ל-VM דרך Nginx, באותה שיטה שבה פרויקט ה-Student Portal פרוס.

הפרויקט הזה **עצמאי ונפרד** מ-`ci-cd-project-main` (Student Portal) — יש לו את ה-repo, ה-workflow, וה-service שלו על ה-VM, אבל הוא רץ **לצד** ה-Student Portal על אותה מכונה, מאחורי אותו Nginx בפורט 80.

---

## מבנה הפרויקט

```
task-manager-project/
├── .github/
│   └── workflows/
│       └── ci.yml              ← workflow של test → build → deploy
├── app/
│   ├── __init__.py
│   ├── main.py                 ← גרסת JSON, קלה, משמשת ל-test/build ב-CI
│   ├── main_v2_mysql.py        ← גרסת MySQL, זו שרצה בפועל על ה-VM
│   └── landing_page.html       ← דף הבית שמוצג בדפדפן
├── deploy/
│   ├── task-manager.service    ← קובץ systemd להעתקה ל-VM
│   ├── nginx-task-manager.conf ← location blocks להוספה ל-Nginx הקיים
│   └── schema.sql               ← יצירת ה-DB והטבלה ב-MySQL
├── tests/
│   ├── __init__.py
│   └── test_main.py            ← 10 טסטים על גרסת ה-JSON
├── tasks.json                  ← קובץ נתונים לגרסת ה-JSON (זרעים לדוגמה)
├── requirements.txt
├── .gitignore
└── README.md
```

---

## מודל הנתונים – Task

| שדה | תיאור |
|-----|--------|
| `id` | מזהה ייחודי (נוצר אוטומטית) |
| `title` | כותרת המשימה |
| `description` | תיאור חופשי (אופציונלי) |
| `status` | `pending` / `in_progress` / `done` |
| `priority` | `low` / `medium` / `high` |

## API Endpoints

| Method | Path | תיאור |
|--------|------|--------|
| GET | `/` | דף הבית (HTML) |
| GET | `/health` | בדיקת תקינות |
| GET | `/tasks` | כל המשימות (אפשר לסנן עם `?status=done`) |
| GET | `/tasks/{id}` | משימה בודדת |
| POST | `/tasks` | יצירת משימה |
| PUT | `/tasks/{id}` | עדכון משימה |
| DELETE | `/tasks/{id}` | מחיקת משימה |

---

## שלב א – יצירת ה-repo וה-CI

**1. צרו repo חדש ונפרד ב-GitHub** (למשל `task-manager-project`) ודחפו אליו את התיקייה הזו:

```bash
cd task-manager-project
git init
git add .
git commit -m "Initial task manager project"
git branch -M main
git remote add origin https://github.com/<your-username>/task-manager-project.git
git push -u origin main
```

**2. בדקו טסטים מקומית (אופציונלי):**

```bash
pip install -r requirements.txt
pytest tests/ -v
```

קובץ ה-`ci.yml` כבר קיים ב-`.github/workflows/` — עם push ל-`main` יופעלו אוטומטית שלושת ה-jobs: `test`, `build`, `deploy`.

---

## שלב ב – רישום Self-Hosted Runner נוסף על אותו VM

> **חשוב:** מכיוון שזה repo נפרד מ-Student Portal, ל-GitHub Actions צריך runner **רשום ל-repo הזה ספציפית**. אפשר להשתמש באותו VM, פשוט מריצים runner נוסף עם שם ותיקיית עבודה שונים.

```bash
mkdir task-manager-runner && cd task-manager-runner
curl -o actions-runner-linux-x64-2.319.0.tar.gz -L \
  https://github.com/actions/runner/releases/download/v2.319.0/actions-runner-linux-x64-2.319.0.tar.gz
tar xzf ./actions-runner-linux-x64-2.319.0.tar.gz

./config.sh --url https://github.com/<your-username>/task-manager-project --token <YOUR_TOKEN> --name task-manager-runner

sudo ./svc.sh install
sudo ./svc.sh start
```

**הגדרת Secrets ב-GitHub** (Settings → Secrets and variables → Actions) של ה-repo החדש:

| Secret Name | ערך לדוגמה |
|-------------|------------|
| `DB_HOST` | `localhost` |
| `DB_USER` | `task_user` |
| `DB_PASSWORD` | `your_password` |
| `DB_NAME` | `task_manager` |

---

## שלב ג – הגדרת MySQL על ה-VM

```bash
mysql -u root -p
```

```sql
CREATE DATABASE task_manager;
CREATE USER 'task_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON task_manager.* TO 'task_user'@'localhost';
FLUSH PRIVILEGES;
EXIT;
```

הרצת הסכמה (טבלת `tasks`):

```bash
mysql -u root -p < deploy/schema.sql
```

---

## שלב ד – systemd service על ה-VM

```bash
sudo cp deploy/task-manager.service /etc/systemd/system/task-manager.service
sudo nano /etc/systemd/system/task-manager.service   # עדכנו את <repo-name> לנתיב האמיתי
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable task-manager
sudo systemctl start task-manager

# בדיקה ישירה על פורט 8001 (עוקף את Nginx)
curl http://localhost:8001/health
```

---

## שלב ה – חשיפה דרך Nginx (לצד Student Portal)

האפליקציה רצה על פורט **8001**, ותיחשף דרך אותו Nginx שכבר מריץ את Student Portal בפורט 80, תחת הנתיב `/task-manager/`.

```bash
sudo nano /etc/nginx/sites-available/student-portal
```

הוסיפו את שני ה-`location` blocks מתוך `deploy/nginx-task-manager.conf` **בתוך** ה-`server { ... }` הקיים (לפני ה-`}` הסוגר). **אל תיצרו** `server` block נפרד עם `listen 80;` נוסף — פורט 80 כבר תפוס על ידי ה-site הקיים.

```bash
sudo nginx -t
sudo systemctl restart nginx
```

**בדיקה:**

```bash
curl http://localhost/task-manager/health
curl http://<VM-IP>/task-manager/tasks
```

פתחו בדפדפן: `http://<VM-IP>/task-manager/` — בדיוק כמו שאתם ניגשים היום ל-landing page של Student Portal ב-`http://<VM-IP>/`.

> הקישורים בדף הבית (`landing_page.html`) יחסיים בכוונה (`href="tasks"` ולא `href="/tasks"`), כך שהם עובדים גם ישירות על פורט 8001 וגם מאחורי הנתיב `/task-manager/` ב-Nginx.

---

## טבלת בדיקות – Checklist

| בדיקה | עובר? |
|--------|-------|
| `pytest` עובר על כל 10 הטסטים | ☐ |
| `build` job מצליח עם curl לפורט 8001 | ☐ |
| ה-workflow מופעל אוטומטית על push ל-main | ☐ |
| `deploy` job רץ על ה-runner הרשום ל-repo הזה | ☐ |
| ה-service `task-manager` קם מחדש אחרי deploy | ☐ |
| `POST /task-manager/tasks` שומר ב-MySQL | ☐ |
| `curl http://localhost/task-manager/health` עובר דרך פורט 80 | ☐ |
| הגישה לדף הבית עובדת מהדפדפן דרך `http://<VM-IP>/task-manager/` | ☐ |

---

## פקודות שימושיות

```bash
# סטטוס השירות
sudo systemctl status task-manager

# לוגים של השירות
sudo journalctl -u task-manager -f

# סטטוס ה-runner הייעודי לפרויקט הזה
cd ~/task-manager-runner
./svc.sh status
```
