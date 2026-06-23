from dotenv import load_dotenv
from openai import OpenAI
import json
import requests
import os

load_dotenv()
client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

def get_weather(city: str): #weather api calling logic
    url = f"https://wttr.in/{city}?format=%C+%t" #open source weather api, we don't need to create apis for weather
    response = requests.get(url)

    if response.status_code == 200:
        return f"The weather in {city} is {response.text}."
    
    return "Something went wrong"

def run_command(cmd: str): #executing system commands logic
    result = os.system(cmd)
    return result
COMPANY_TO_SYMBOL = {
    "apple": "AAPL",
    "tesla": "TSLA",
    "microsoft": "MSFT",
    "google": "GOOGL",
    "amazon": "AMZN",
    "tcs": "TCS.NS",
    "infosys": "INFY.NS",
    "reliance": "RELIANCE.NS"
}
def get_stock_price(symbol: str):
    symbol = COMPANY_TO_SYMBOL.get(symbol.lower(), symbol)

    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"

    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    try:
        response = requests.get(url, headers=headers)

        print("Status:", response.status_code)

        data = response.json()

        if data["chart"]["result"] is None:
            return f"Stock symbol {symbol} not found."

        price = data["chart"]["result"][0]["meta"]["regularMarketPrice"]

        return f"The current stock price of {symbol} is {price} USD."

    except Exception as e:
        return f"Error fetching stock price: {str(e)}"

available_tools = {
    "get_weather": get_weather, #using get_weather function where we designed our weather api calling logic
    "run_command": run_command,#using run_commad function where we designed our running system commands logic.
    "get_stock_price": get_stock_price#using get_stock_price function where we designed our stock price api calling logic
}

SYSTEM_PROMPT = f"""
    You are an helpfull AI Assistant who is specialized in resolving user query.
    You work on start, plan, action, observe mode.

    For the given user query and available tools, plan the step by step execution, based on the planning,
    select the relevant tool from the available tool. and based on the tool selection you perform an action to call the tool.

    Wait for the observation and based on the observation from the tool call resolve the user query.

    Rules:
    - Follow the Output JSON Format.
    - Always perform one step at a time and wait for next input
    - Carefully analyse the user query
    - Don't do all steps one at a time, go one by one, step by step response

    Output JSON Format:
    {{
        "step": "string",
        "content": "string",
        "function": "The name of function if the step is action",
        "input": "The input parameter for the function",
    }}

    Available Tools:
    - "get_weather": Takes a city name as an input and returns the current weather for the city.
    - "run_command": Takes linux command as a string and executes the command and returns the output after executing it.
    - "get_stock_price": Takes a stock symbol as input and returns the current stock price.

    Example:
    User Query: What is the weather of new york?
    Output: {{ "step": "plan", "content": "The user is interseted in weather data of new york" }}
    Output: {{ "step": "plan", "content": "From the available tools I should call get_weather" }}
    Output: {{ "step": "action", "function": "get_weather", "input": "new york" }}
    Output: {{ "step": "observe", "output": "12 Degree Cel" }}
    Output: {{ "step": "output", "content": "The weather for new york seems to be 12 degrees." }}

    User Query: What is the stock price of Apple?
    Output: {{ "step": "plan", "content": "The user wants the current stock price of Apple." }}
    Output: {{ "step": "plan", "content": "I should use the get_stock_price tool." }}
    Output: {{"step": "action", "function": "get_stock_price", "input": "Apple" }}
    Output: {{ "step": "observe", "output": "The current stock price of Apple is 214.35 USD." }}
    Output: {{"step": "output", "content": "Apple stock is currently trading at 214.35 USD." }}

"""

#automating the agent (llm+tools(get_weather,run_command))

def run_agent(query):

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": query}
    ]

    while True:

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            response_format={"type": "json_object"},
            messages=messages
        )

        content = response.choices[0].message.content

        messages.append({
            "role": "assistant",
            "content": content
        })

        parsed_response = json.loads(content)

        if parsed_response.get("step") == "plan":
            continue

        elif parsed_response.get("step") == "action":

            tool_name = parsed_response.get("function")
            tool_input = parsed_response.get("input")

            if tool_name in available_tools:

                output = available_tools[tool_name](tool_input)

                messages.append({
                    "role": "user",
                    "content": json.dumps({
                        "step": "observe",
                        "output": output
                    })
                })

                continue

            return f"Tool '{tool_name}' not found"

        elif parsed_response.get("step") == "output":

            return parsed_response.get("content")

    return "No response generated."