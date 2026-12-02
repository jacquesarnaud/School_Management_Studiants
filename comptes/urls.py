from django.urls import path
from .views import Accueille, Connecter, Deconnection

urlpatterns = [
    path('',Accueille.as_view(),name='accueille' ),
    path('connexion/',Connecter.as_view(),name='connexion' ),
    path('Deconnexion/', Deconnection, name='Deconnexion'),

    ]
