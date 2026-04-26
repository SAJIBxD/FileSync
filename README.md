Run the project after installing the requirements.  

```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```

Open http://127.0.0.1:8000 in your browser.  
Create a user from the create-user page.  
Go to /<your-username> and log in.  
Upload files from the page after logging in.  
Your files will appear in the list.   
You can also use the API.
