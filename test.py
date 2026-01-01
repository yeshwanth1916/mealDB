import requests

try:
    response = requests.get('http://127.0.0.1:5000/?meal_name=chicken', headers={'User-Agent': 'PostmanRuntime/7.0.0'})
    print('Status:', response.status_code)
    print('Content-Type:', response.headers.get('Content-Type'))
    if response.status_code == 200:
        if 'application/json' in response.headers.get('Content-Type', ''):
            data = response.json()
            print('Meal:', data.get('meal', {}).get('strMeal'))
            print('Ingredients:', data.get('ingredient_count'))
        else:
            print('Response is not JSON:', response.text[:200])
    else:
        print('Error:', response.text)
except Exception as e:
    print('Exception:', e)