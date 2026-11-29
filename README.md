## Opettajien koepankki
- Sovelluksessa käyttäjät (opettajat) pystyvät jakamaan kokeitaan
- Käyttäjä pystyy luomaan tunnuksen ja kirjautumaan sisään sovellukseen.
- Käyttäjä pystyy lisäämään kokeita, muokkaamaan sen tietoja ja poistamaan kokeen
- Käyttäjä näkee sovellukseen lisätyt kokeet
- Käyttäjä pystyy etsimään kokeita aineen, pitämisvuoden ja opettajan mukaan
- Käyttäjäsivu näyttää, montako koetta on lisännyt ja listaa lisätyt kokeet
- Käyttäjä pystyy valitsemaan eri aineiden, vuosien, opettajien kokeita ja kirjoittamaan niihin kommentteja

## Ohjeet tarkastajalle:

Aja ensin

```
$ pip install flask
```

Seuraavalla komennolla saat taulut tietokantaan
```
$ sqlite3 database.db < schema.sql
```
Jos olet koepankki-repositorion juuressa, niin ohjelma ajaa itsensä komennolla
```
$ flask run
```

## Kommentteja tarkistukseen
- Palautteen mukaisia korjauksia tehty
- Käyttäjäsivu lisätty
- Koe lisätään pdf:nä
- Kokeiden kommentointia ei ole lisätty, koska ei vielä hyvää ajatusta, miten toteuttaa
- CSRF-aukkoon ei ole uhrattu vielä aikaa yhtään. 
