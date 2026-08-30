
import logging
from functools import wraps
from collections import defaultdict
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Avg
from django.shortcuts import get_object_or_404, redirect, render

from comptes.models import Utilisateur
from notes.models import Absence, Note
from scolarite.models import Classe, Etudiant, Matiere, Professeur

from .forms import *
from .generateur import generer_email, generer_matricule, generer_mot_de_passe


logger = logging.getLogger(__name__)



# ── Admin ────────────────────────────────────────────────────────────────────

def role_requis(role):
    def decorateur(vue):
        @wraps(vue)
        @login_required
        def wrapper(request, *args, **kwargs):
            if getattr(request.user, "role", None) != role:
                raise PermissionDenied("Vous n'avez pas l'autorisation d'accéder à cette page.")
            return vue(request, *args, **kwargs)
        return wrapper
    return decorateur


# @role_requis('admin')
# # def admin_dashboard(request):
 
@role_requis('admin')
def afficher_utilisateur(request):
    role = request.GET.get('role')

    if role:
        utilisateurs = Utilisateur.objects.filter(role=role)
    else:
        utilisateurs = Utilisateur.objects.all()
    context = {
            "nb_utilisateurs": Utilisateur.objects.count(),
            "nb_etudiants": Etudiant.objects.count(),
            "nb_professeurs": Professeur.objects.count(),
            "nb_classes": Classe.objects.count(),
            "nb_matieres": Matiere.objects.count(),
            'utilisateurs': utilisateurs,
            'role': role,
        }
    return render(request, "scolarite/admin/accueille_admin.html", context)
    

@role_requis('admin')
def identifiant(request):

    return render(request, 'scolarite/admin/identifiants.html')


@role_requis('admin')
def list_etudiant(request):
    etudiants = Etudiant.objects.select_related('classe', 'id_user').all()
    return render(request, "scolarite/admin/liste_etud_registe.html", {"etudiants": etudiants})


@role_requis('admin')
def ajouter_etudiant(request):
    if request.method == "POST":
        form = Etudiantforms(request.POST)
        if form.is_valid():
            nom = form.cleaned_data["nom"]
            prenom = form.cleaned_data["prenom"]
            age = int(form.cleaned_data["age"])
            classe_id = form.cleaned_data["classe"]

            matricule = generer_matricule(nom, prenom)
            email = generer_email(nom, prenom, "etudiant")
            mot_de_passe = generer_mot_de_passe()

            try:
                with transaction.atomic():
                    user = Utilisateur.objects.create_user(
                        username=email,
                        email=email,
                        password=mot_de_passe,
                        first_name=nom,
                        last_name=prenom,
                        role="etudiant",
                    )
                    Etudiant.objects.create(
                        matricule=matricule,
                        nom=nom,
                        prenom=prenom,
                        age=age,
                        classe=classe_id,
                        id_user=user,
                    )

                messages.success(request, f"L'étudiant {nom} {prenom} a été enregistré.")
                logger.info(
                            "Étudiant ajouter : id=%s | matricule=%s | nom=%s %s",
                            user, matricule, nom, prenom,
                        )
                return render(request, "scolarite/admin/identifiants.html", {
                    "nom": nom,
                    "prenom": prenom,
                    "email": email,
                    "mot_de_passe": mot_de_passe,
                    "matricule": matricule,
                    "role": "etudiant",
                })
            except Exception:
                logger.exception(
                        "Une erreur est survenue pendant l'enregistrement de l'etudiant: id=%s | matricule=%s | nom=%s %s",
                       matricule, nom, prenom,
                    )
                messages.error(request, "Une erreur est survenue pendant l'enregistrement.")
    else:
        form = Etudiantforms()

    return render(request, "scolarite/admin/ajouter_etudiant.html", {"form": form})


@role_requis('admin')
def suprimer_etudiant(request, pk):
    etudiant = get_object_or_404(Etudiant, pk=pk)
    if request.method == 'POST':
        logger.info(
            "Étudiant supprimé : id=%s | matricule=%s | nom=%s %s",
            etudiant.pk, etudiant.matricule, etudiant.nom, etudiant.prenom,
        )
        etudiant.id_user.delete()
        messages.success(request, "Étudiant supprimé.")
        return redirect('liste_etu')

    return render(request, "scolarite/admin/supprimer.html", {"etudiant": etudiant})


@role_requis('admin')
def detail_etudiant(request, pk):
    etudiant = get_object_or_404(Etudiant, pk=pk)
    return render(request, "scolarite/admin/detail.html", {"etudiant": etudiant})


@role_requis('admin')
def modifier_etudiant(request, pk):
    etudiant = get_object_or_404(Etudiant, pk=pk)

    if request.method == "POST":
        form = Etudiantforms(request.POST, instance=etudiant)
        if form.is_valid():
            form.save()
            logger.info(
                "Étudiant modifié : id=%s | matricule=%s",
                etudiant.pk, etudiant.matricule,
            )
            messages.success(request, 'Modification effectuée.')
            return redirect("liste_etu")

        logger.warning(
            "Modification étudiant invalide : id=%s | erreurs=%s",
            etudiant.pk, form.errors,
        )
        messages.error(request, 'Erreur : modification non prise en compte.')
    else:
        form = Etudiantforms(instance=etudiant)

    return render(request, "scolarite/admin/update.html", {"form": form})


@role_requis('admin')
def ajouter_professeur(request):
    if request.method == 'POST':
        form = Professeurforms(request.POST)
        if form.is_valid():
            nom = form.cleaned_data['nom']
            prenom = form.cleaned_data['prenom']
            age = int(form.cleaned_data['age'])
            classe = form.cleaned_data['classe']
            matiere = form.cleaned_data['matiere']

            email = generer_email(nom, prenom, 'professeur')
            mot_de_passe = generer_mot_de_passe()

            try:
                with transaction.atomic():
                    user = Utilisateur.objects.create_user(
                        username=email,
                        email=email,
                        password=mot_de_passe,
                        first_name=nom,
                        last_name=prenom,
                        role='professeur',
                    )
                    Professeur.objects.create(
                        nom=nom,
                        prenom=prenom,
                        age=age,
                        matiere=matiere,
                        classe=classe,
                        id_user=user,
                    )
                logger.info(
                    "Professeur ajouté : nom=%s %s | email=%s", nom, prenom, email
                )
                messages.success(request, f"Le professeur {nom} {prenom} a été enregistré.")
                return render(request, 'scolarite/admin/identifiants.html', {
                    'email': email,
                    'mot_de_passe': mot_de_passe,
                })
            except Exception:
                messages.error(request, "Une erreur est survenue pendant l'enregistrement.")
    else:
        form = Professeurforms()

    return render(request, 'scolarite/admin/ajouter_prof.html', {'form': form})


@role_requis('admin')
def suprimer_professeur(request, pk):
    professeur = get_object_or_404(Professeur, pk=pk)
    if request.method == 'POST':
        logger.info(
            "Professeur supprimé : id=%s | nom=%s %s",
            professeur.pk, professeur.nom, professeur.prenom,
        )
        professeur.id_user.delete()
        messages.success(request, "Professeur supprimé.")
        return redirect('liste_prof')

    return render(request, "scolarite/admin/supprimer_prof.html", {"professeur": professeur})


@role_requis('admin')
def detail_professeur(request, pk):
    professeur = get_object_or_404(Professeur, pk=pk)
    return render(request, "scolarite/admin/detail_prof.html", {"professeur": professeur})


@role_requis('admin')
def list_professeur(request):
    professeurs = Professeur.objects.select_related('classe', 'matiere', 'id_user').all()
    return render(request, "scolarite/admin/liste_prof_registe.html", {"professeurs": professeurs})


@role_requis('admin')
def modifier_professeur(request, pk):
    professeur = get_object_or_404(Professeur, pk=pk)

    if request.method == "POST":
        form = Professeurforms(request.POST, instance=professeur)
        if form.is_valid():
            form.save()
            logger.info(
                "Professeur modifié : id=%s | nom=%s %s",
                professeur.pk, professeur.nom, professeur.prenom,
            )
            messages.success(request, 'Modification effectuée.')
            return redirect("liste_prof")
        messages.error(request, 'Erreur : modification non prise en compte.')
    else:
        form = Professeurforms(instance=professeur)

    return render(request, "scolarite/admin/update_prof.html", {"form": form})


@role_requis('admin')
def liste_classe(request):
    # Ajusté : décorateur ajouté (manquait).
    classes = Classe.objects.all()
    if request.method == 'POST':
        form = Classefroms(request.POST)
        if form.is_valid():
            form.save()
            logger.info("Classe ajoutée : id=%s | classe=%s", form.instance.pk, form.instance)
            messages.success(request, 'Classe ajoutée.')
            return redirect('liste_classe')
    else:
        form = Classefroms()

    return render(request, "scolarite/admin/liste_classe.html", {'classes': classes, 'form': form})


@role_requis('admin')
def modifier_classe(request, pk):
    classe = get_object_or_404(Classe, pk=pk)

    if request.method == 'POST':
        form = Classefroms(request.POST, instance=classe)
        if form.is_valid():
            form.save()
            logger.info("Classe modifiée : id=%s | classe=%s", classe.pk, classe)
            return redirect('liste_classe')
    else:
        form = Classefroms(instance=classe)

    return render(request, "scolarite/admin/modifier_classe.html", {'form': form, 'classe': classe})


@role_requis('admin')
def supprimer_classe(request, pk):
    classe = get_object_or_404(Classe, pk=pk)

    if request.method == 'POST':
        logger.info("Classe supprimée : id=%s | classe=%s", classe.pk, classe)
        classe.delete()
        return redirect('liste_classe')

    return render(request, "scolarite/admin/supprimer_classe.html", {'classe': classe})


@role_requis('admin')
def liste_matiere(request):
    matieres = Matiere.objects.all()
    if request.method == 'POST':
        form = Matierefroms(request.POST)
        if form.is_valid():
            form.save()
            logger.info("Matière ajoutée : id=%s | matière=%s", form.instance.pk, form.instance)
            messages.success(request, 'Matière ajoutée.')
            return redirect('liste_matiere')
    else:
        form = Matierefroms()

    return render(request, "scolarite/admin/liste_matiere.html", {'form': form, 'matieres': matieres})


@role_requis('admin')
def modifier_matiere(request, pk):
    matiere = get_object_or_404(Matiere, pk=pk)

    if request.method == 'POST':
        form = Matierefroms(request.POST, instance=matiere)
        if form.is_valid():
            form.save()
            logger.info("Matière modifiée : id=%s | matière=%s", matiere.pk, matiere)
            return redirect('liste_matiere')
    else:
        form = Matierefroms(instance=matiere)

    return render(request, "scolarite/admin/modifier_matiere.html", {'form': form, 'matiere': matiere})


@role_requis('admin')
def supprimer_matiere(request, pk):
    matiere = get_object_or_404(Matiere, pk=pk)

    if request.method == 'POST':
        logger.info("Matière supprimée : id=%s | matière=%s", matiere.pk, matiere)
        matiere.delete()
        return redirect('liste_matiere')

    return render(request, "scolarite/admin/supprimer_matiere.html", {'matiere': matiere})


# ── Professeur ───────────────────────────────────────────────────────────────

@role_requis('professeur')
def prof_dashboard(request):
    professeur = request.user.professeur
    return render(request, 'scolarite/professeur/accueille_professeur.html', {
        'professeur': professeur,
    })


@role_requis('professeur')
def ajouter_note(request, pk):
    professeur = request.user.professeur
    etudiant = get_object_or_404(Etudiant, pk=pk, classe=professeur.classe)
    matiere = professeur.matiere

    if request.method == 'POST':
        form = NoteForm(request.POST)
        if form.is_valid():
            note = form.save(commit=False)
            note.etudiant = etudiant
            note.matiere = matiere
            note.save()
            logger.info(
                "Note ajoutée : étudiant=%s | matière=%s | note=%s | professeur=%s",
                etudiant.pk, matiere, note.note, professeur.pk,
            )
            messages.success(request, "Note enregistrée.")
            return redirect('mes_etudiant')
        logger.warning(
            "Échec validation note : étudiant=%s | erreurs=%s",
            etudiant.pk, form.errors,
        )
    else:
        form = NoteForm()

    return render(request, 'scolarite/professeur/ajouter_note.html', {
        'etudiant': etudiant,
        'matiere': matiere,
        'form': form,
    })


@role_requis('professeur')
def mes_etudiant(request):

    professeur = request.user.professeur
    etudiants = list(Etudiant.objects.filter(classe=professeur.classe))

    notes_par_etudiant = {}
    for note in Note.objects.filter(
        etudiant__in=etudiants, matiere=professeur.matiere
    ).select_related('matiere'):
        notes_par_etudiant.setdefault(note.etudiant_id, []).append(note)

    moyennes = (
        Note.objects.filter(etudiant__in=etudiants, matiere=professeur.matiere)
        .values('etudiant_id')
        .annotate(moyenne=Avg('note'))
    )
    moyenne_par_etudiant = {m['etudiant_id']: m['moyenne'] for m in moyennes}

    for etu in etudiants:
        etu.notes = notes_par_etudiant.get(etu.pk, [])
        etu.moyenne = moyenne_par_etudiant.get(etu.pk)

    return render(request, 'scolarite/professeur/mes_etudiant.html', {'etudiants': etudiants})

def ajouter_absence(request):
    professeur = request.user.professeur

    if request.method == "POST":
        form = AbsenceForm(professeur, request.POST)

        if form.is_valid():
            absence = form.save(commit=False)
            absence.matiere = professeur.matiere
            absence.save()

            messages.success(
                request,
                "Absence enregistrée avec succès."
            )

            return redirect("ajouter_absence")

    else:
        form = AbsenceForm(professeur)

    return render(
        request,
        "scolarite/professeur/ajouter_absence.html",
        {
            "form": form,
            "matiere": professeur.matiere,
        }
    )
# ── Étudiant ─────────────────────────────────────────────────────────────────

@role_requis('etudiant')
def etu_dashboard(request):
    etudiant = request.user.etudiant
    classe = etudiant.classe
    matieres = Matiere.objects.filter(professeur__classe=classe).distinct()

    return render(request, "scolarite/etudiants/accueille_etudiant.html", {
        "etudiant": etudiant,
        "classe": classe,
        "matieres": matieres,
    })


@role_requis('etudiant')
def mes_notes(request):
    etudiant = request.user.etudiant
    notes = ( Note.objects .filter(etudiant=etudiant) .select_related('matiere') .order_by('matiere__nom_matiere', 'id') )
    notes_par_matiere = defaultdict(list)
    for note in notes:
        notes_par_matiere[note.matiere].append(note)
    matieres = []
    for matiere, notes_matiere in notes_par_matiere.items():
        moyenne = sum( note.note for note in notes_matiere ) / len(notes_matiere)
        matieres.append({ 'matiere': matiere, 'notes': notes_matiere, 'moyenne': moyenne, })
    
    return render( request, 'scolarite/etudiants/notes.html', { 'etudiant': etudiant, 'matieres': matieres, } )

@role_requis('etudiant')
def mes_absences(request):
    etudiant = request.user.etudiant
    absences = Absence.objects.filter(etudiant=etudiant).select_related('matiere').order_by('-date')

    total_absences = absences.count()

    return render(request, 'scolarite/etudiants/absences.html', {
        'etudiant': etudiant,
        'absences': absences,
        'total_absences': total_absences,
    })