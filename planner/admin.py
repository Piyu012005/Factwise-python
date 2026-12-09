
from django.contrib import admin

from .models import User, Team, Board, Task

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('name', 'display_name', 'creation_time')
    search_fields = ('name', 'display_name')

@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ('name', 'admin', 'creation_time')
    search_fields = ('name',)
    filter_horizontal = ('members',)

@admin.register(Board)
class BoardAdmin(admin.ModelAdmin):
    list_display = ('name', 'team', 'status', 'creation_time')
    list_filter = ('status',)
    search_fields = ('name',)

@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'board', 'user', 'status')
    list_filter = ('status',)
    search_fields = ('title',)