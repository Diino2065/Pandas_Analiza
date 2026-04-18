import re
import sys
import pandas as pd

izvjestaj = pd.read_csv("policijski_izvjestaj.csv")
osumnjiceni = pd.read_csv("osumnjiceni.csv")
kartice = pd.read_csv("pristupne_kartice.csv")
svjedoci = pd.read_csv("izjave_svjedoka.csv")
telefoni = pd.read_csv("telefonski_zapisi.csv")
finansije = pd.read_csv("finansijski_zapisi.csv")

# Slucaj i vremenski okvir iz PI
slucaj = izvjestaj.loc[izvjestaj["izvjestaj_id"] == "PI-019"].iloc[0]
match = re.search(r"(\d{2}:\d{2})-(\d{2}:\d{2})", slucaj["opis"])
if not match:
    raise ValueError("Nije pronadjen vremenski okvir smrti u opisu PI-019.")

window_start = pd.to_datetime(f"{slucaj['datum']} {match.group(1)}")
window_end = pd.to_datetime(f"{slucaj['datum']} {match.group(2)}")

print("=== SLUCAJ PI-019 ===")
print(slucaj[["datum", "vrijeme", "lokacija", "tip", "opis"]].to_string())
print(f"\nVremenski okvir smrti (iz opisa): {window_start.time()} - {window_end.time()}")

#  ko  bio Tech Hubu
kartice["ulaz_dt"] = pd.to_datetime(kartice["datum"] + " " + kartice["vrijeme_ulaza"], errors="coerce")
kartice["izlaz_dt"] = pd.to_datetime(
    kartice["datum"] + " " + kartice["vrijeme_izlaza"].fillna("23:59"),
    errors="coerce",
)

suspect_names = set(osumnjiceni["ime_prezime"])
prilika = kartice[
    (kartice["zgrada"] == "Tech Hub")
    & (kartice["ime_prezime"].isin(suspect_names))
    & (kartice["ulaz_dt"] <= window_end)
    & (kartice["izlaz_dt"] >= window_start)
][["ime_prezime", "datum", "vrijeme_ulaza", "vrijeme_izlaza"]].sort_values("ime_prezime")

print("\n=== DOKAZ A: PRISUSTVO U VREMENU UBISTVA (PANDAS FILTER) ===")
print(prilika.to_string(index=False))

#  direktna pominjanja i kretanje
cilj = "Emir Begovi\u0107"
svjedoci_emir = svjedoci[
    svjedoci["spominje_osumnjicenog"] == cilj
][["izjava_id", "svjedok", "datum", "vrijeme", "opis"]]

print("\n=== DOKAZ B: SVJEDOCI KOJI POMINJU EMIRA ===")
print(svjedoci_emir.to_string(index=False))

# Uskladjivanje opisa osobe iz IZ-003 sa profilom osumnjicenih
profil = osumnjiceni[
    (osumnjiceni["visina_cm"] >= 180) & (osumnjiceni["boja_kose"] == "crna")
][["ime_prezime", "visina_cm", "boja_kose"]]

profil_u_prozoru = profil.merge(prilika[["ime_prezime"]], on="ime_prezime", how="inner")

print("\n=== DOKAZ C: 'VISOK, TAMNA KOSA' + PRISUSTVO U PROZORU ===")
print(profil_u_prozoru.to_string(index=False))

#  Telefonska aktivnost
telefon_emir = str(osumnjiceni.loc[osumnjiceni["ime_prezime"] == cilj, "telefon"].iloc[0])
pozivi_emir = telefoni[
    (telefoni["datum"] == str(slucaj["datum"]))
    & (telefoni["vrijeme"].between("19:30", "22:30"))
    & (
        (telefoni["telefon_pozivatelja"].astype(str) == telefon_emir)
        | (telefoni["telefon_primaoca"].astype(str) == telefon_emir)
    )
][["zapis_id", "telefon_pozivatelja", "telefon_primaoca", "vrijeme", "tip", "trajanje_sekundi"]]

print("\n=== DOKAZ D: TELEFONSKI ZAPISI ZA EMIRA (19:30-22:30) ===")
print(pozivi_emir.to_string(index=False))

#  Finansijski motiv
motiv_osiguranje = finansije[
    (finansije["ime_prezime"].isin(["Emina Softi\u0107", cilj]))
    & (finansije["kategorija"].isin(["osiguranje", "kredit", "porez", "poslovanje"]))
    & (
        finansije["opis"].str.contains(
            "korisnik u slucaju smrti|osiguran|kredit|dug|Neuspjela transakcija",
            case=False,
            na=False,
        )
    )
][["zapis_id", "ime_prezime", "datum", "iznos_KM", "opis", "kategorija"]].sort_values(["ime_prezime", "datum"])

print("\n=== DOKAZ E: FINANSIJSKI MOTIV ===")
print(motiv_osiguranje.to_string(index=False))

#  Zakljucak
print("\n=== ZAKLJUCAK ===")
print("Najvjerovatniji pocinilac: Emir Begovic")
print("Motiv: finansijska korist od partnerskog zivotnog osiguranja + akutni finansijski pritisak (dugovi i neuspjela transakcija na dan ubistva).")
