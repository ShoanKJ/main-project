Initial commands

django-admin startproject mock_interview
cd mock_interview
python manage.py startapp interviews
python manage.py startapp analytics
pip install -r requirements.txt

python manage.py makemigrations interviews analytics
python manage.py migrate
python manage.py showmigrations interviews

python manage.py runserver


Questions

[technical] Explain how Django's ORM handles transactions and when you'd use select_related vs prefetch_related.
“Django’s ORM ensures consistency by wrapping operations in transactions, either automatically per request or explicitly with transaction.atomic(). For query optimization, I use select_related when fetching single related objects via joins, and prefetch_related when dealing with collections like many-to-many relationships. For example, in a project where we had performance issues with N+1 queries, I applied select_related for author lookups and prefetch_related for reviews, which reduced query count dramatically and improved response times.”




