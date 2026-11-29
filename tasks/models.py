from django.db import models

# Create your models here.
class Task(models.Model):

    class Priority(models.TextChoices):
        LOW = 'low','Low'
        MEDIUM = 'medium','Medium'
        HIGH = 'high', 'High'
    title = models.CharField(max_length = 200)
    description = models.TextField()
    completed = models.BooleanField(default=False)
    due_date = models.DateField( null = True, blank = True)
    parent = models.ForeignKey('self', on_delete = models.CASCADE, null = True, blank = True, related_name = 'subtasks')
    created_at = models.DateTimeField(auto_now_add = True)
    updated_at = models.DateTimeField(auto_now = True)
    
    priority = models.CharField(
        max_length = 10, 
        choices = Priority.choices, 
        default = Priority.MEDIUM
    )
    
    recurrence = models.CharField(
        max_length=20,
        choices=[
            ('monthly','Monthly')
        ],
        null=True,
        blank=True,
        default=None
    )

    def __str__(self):
        return self.title