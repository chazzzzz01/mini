from django.shortcuts import render
from django.http import JsonResponse
from .interpreter import Interpreter

def index(request):
    return render(request, 'index.html')

def executed(request):
    if request.method == 'POST':
        code = request.POST.get('code', '')
        interpreter = Interpreter()
        result = interpreter.run(code)
        return JsonResponse({'result': result})
    return JsonResponse({'result': 'Invalid request'})
