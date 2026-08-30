from django import forms
from .models import*
from notes.models import *

class Etudiantforms(forms.ModelForm):
    class Meta:
        model = Etudiant
        fields = ['nom','prenom','age','classe']



class Professeurforms(forms.ModelForm):
    class Meta:
        model = Professeur
        fields = ['nom','prenom','age','classe','matiere']

class Classefroms(forms.ModelForm):
    class Meta:
        model = Classe
        fields = ['nom_classe']

class Matierefroms(forms.ModelForm):
    class Meta:
        model = Matiere
        fields = ['nom_matiere']

class NoteForm(forms.ModelForm):
    class Meta:
        model = Note
        fields = ["note"]

    def clean_note(self):
        note = self.cleaned_data["note"]
        if not 0 <= note <= 20:
            raise forms.ValidationError("La note doit être comprise entre 0 et 20.")
        return note

class AbsenceForm(forms.ModelForm):
    class Meta: 
        model = Absence
        fields = ['etudiant', 'date', 'status']

    widgets = { 
        'date': forms.DateInput(
            format='%d/%m/%Y',
            attrs={
                'type': 'date',
                "placeholder": "JJ/MM/AAAA",
            } ),
        }
    
    def __init__(self, professeur, *args, **kwargs): 
        super().__init__(*args, **kwargs)
        self.fields['etudiant'].queryset = Etudiant.objects.filter( classe=professeur.classe )
        self.fields['status'].choices = Absence.STATUTS