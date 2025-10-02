# עולם הקולנוע של שרון - פרויקט Flask להרצה ב-Bolt AI / Replit

## תיאור כללי
פרויקט Flask אינטרנטי דו-כיווני (RTL) בעברית, עם UI כהה ומודרני בסגנון IMDb ו-Rotten Tomatoes.
מאחד מידע מ-TMDB, OMDb (לדרוג IMDb), RT (Mock), ומציע אינטגרציה עם OpenAI ChatGPT לעזרה בצ'אט.
מתוכנן להרצה פשוטה ורציפה בתוך סביבת Replit ו-Bolt AI.

## מבנה הפרויקט
- .replit - פקודת הפעלה מבוססת Bash ו-start.sh
- start.sh - סקריפט הרצה שמתקין את התלויות ומפעיל Gunicorn עם Flask
- requirements.txt - רשימת תלות מדויקת לגרסאות יציבות
- app.py - אפליקציית Flask עם תחילת תשתית בסיסית, endpoints, DB seed פשוט לקופונים
- templates/ - קבצי HTML עם RTL, נושאים כהים, דפים: בית, חיפוש, סרט, מבצעים, צ'אט, אודות
- static/ - CSS ו-JS קלילים, תוספות ל-UX בעברית
- scripts/ - סקריפט אבחון diagnose.sh להרצת בדיקות אוטומטיות בסביבה

## הפעלה ב-Bolt AI / Replit
ההפעלה מתבצעת בקלות עם כפתור Run, via:
