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