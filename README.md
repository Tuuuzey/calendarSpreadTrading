get api key from finnhub -> then make .env -> make variable VITE_EARNINGS_API = YOUR_KEY 


backend: 
    uvicorn backend.main:app --reload
frontend:
    npm run dev

earnings calendar
https://finance.yahoo.com/calendar/earnings
