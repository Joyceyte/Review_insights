AI Review Sentiment Analyzer

This project is a Streamlit web application that uses OpenAI’s GPT model to analyze customer reviews, extract overall sentiment, identify key positive and negative themes, and summarize aggregate trends. The app is designed as a demonstration of how AI-driven sentiment analysis can integrate into business operations systems such as Google Sheets or HubSpot CRM.

1. Review Submission
	•	Users can input a customer name and review text directly in the web interface.
	•	On submission, the app calls the OpenAI API to determine:
	•	Overall sentiment (positive / neutral / negative)
	•	Sentiment score (1–5)
	•	Positive and negative keywords

2. Summary Insights
	•	Displays a summary table of:
	•	Most frequent positive keywords
	•	Most frequent negative keywords
	•	Average experience score (1–5)
	•	These metrics update automatically as new reviews are added.

Prerequisites
	•	Python 3.10 or higher
	•	OpenAI API key