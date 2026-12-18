from django.contrib import admin

from .models import Aula, Disciplina, Docente

admin.site.register(Docente)
admin.site.register(Disciplina)
admin.site.register(Aula)
