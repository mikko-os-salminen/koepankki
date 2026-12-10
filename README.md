## Opettajien koepankki
- Sovelluksessa käyttäjät (opettajat) pystyvät jakamaan kokeitaan
- Käyttäjä pystyy luomaan tunnuksen ja kirjautumaan sisään sovellukseen.
- Käyttäjä pystyy lisäämään kokeita, muokkaamaan sen tietoja ja poistamaan kokeen
- Käyttäjä näkee sovellukseen lisätyt kokeet, kun kirjautuu
- Käyttäjä pystyy etsimään kokeita aineen, pitämisvuoden ja opettajan mukaan
- Käyttäjäsivu näyttää, montako koetta on lisännyt ja listaa lisätyt kokeet
- Käyttäjä pystyy valitsemaan eri aineiden, vuosien, opettajien kokeita ja kirjoittamaan niihin kommentteja ja valitsemaan niitä suosikikseen, jotka näkee omalla käyttäjäsivullaan

## Ohjeet tarkastajalle:

Aja ensin

```
$ pip install flask
```

Seuraavalla komennolla saat taulut tietokantaan
```
$ sqlite3 database.db < schema.sql
$ sqlite3 database.db < init.sql
```
Jos olet koepankki-repositorion juuressa, niin ohjelma ajaa itsensä komennolla
```
$ flask run
```
Repositoriossa on myös seed.py, millä voi ajaa tietokantaan kasan testikäyttäjiä ja kokeita. Näiden käyttäjänimet ovat testaaja1, testaaja2, jne, kaikilla salasana on salasana123. Voit ajaa tämän tiedoston tietokannan alustuksen jälkeen ennen ajamista komennolla
```
$ python3 run seed.py
```
