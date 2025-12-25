#!/usr/bin/env python3
"""
Script de debug rapide pour vérifier les données
"""
import pandas as pd
import os

# Lire directement le fichier CSV
file_path = "D:/PROJETS ESSECT 2025-2026/Labor Employment Business Intelligence/data/processed/offres_clustered_20251210_235151.csv"

print("🔍 Lecture du fichier CSV...")
try:
    # Essayer avec point-virgule
    df = pd.read_csv(file_path, sep=';', nrows=5)
    print(f"✅ Lecture avec ; réussie: {len(df)} lignes, {len(df.columns)} colonnes")
    print(f"Colonnes: {list(df.columns)}")
    print("\nPremières lignes:")
    print(df.head(2).to_string())
    
    # Vérifier les colonnes critiques
    critical_cols = ['titre', 'entreprise', 'ville', 'salaire', 'contrat', 'niveau', 'technologies', 'cluster']
    print(f"\n🔍 Recherche des colonnes critiques:")
    for col in critical_cols:
        found = [c for c in df.columns if col in c.lower()]
        if found:
            print(f"  ✅ '{col}' trouvé dans: {found}")
        else:
            print(f"  ❌ '{col}' non trouvé")
            
except Exception as e:
    print(f"❌ Erreur avec ;: {e}")
    try:
        # Essayer avec virgule
        df = pd.read_csv(file_path, sep=',', nrows=5)
        print(f"✅ Lecture avec , réussie: {len(df)} lignes")
    except Exception as e2:
        print(f"❌ Erreur avec ,: {e2}")