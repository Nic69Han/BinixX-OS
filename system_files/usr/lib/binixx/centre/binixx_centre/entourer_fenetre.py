"""La fenêtre « Entourer » : l'écran se fige, on entoure à la souris, et BinixX OS propose quoi en faire (docs/entourer.md).

Au clavier : Entrée prend tout l'écran, puis choisit le premier bouton ; Tab passe au suivant ; Échap revient, puis quitte."""

import argparse
import os
import subprocess
import sys
import tempfile
import time

from PySide6.QtCore import QBuffer, QIODevice, QLockFile, QPointF, QProcess, QProcessEnvironment, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QCursor, QGuiApplication, QIcon, QImage, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QApplication, QFrame, QGraphicsDropShadowEffect, QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget

from . import entourer, launch, theme, widgets

AUBE = QColor("#FFB27A")
LARGEUR_PANNEAU = 310
MARGE = 10                  # on entoure rarement au plus près : un peu d'air autour du tracé
PETIT = 14                  # en dessous, c'est un clic, pas un tracé
MERCI_MS = 1500


def pour_la_lecture(image):
    """L'image telle que Tesseract la lit le mieux : en gris, foncé sur clair, et agrandie (le texte d'un écran est petit pour lui)."""
    gris = image.convertToFormat(QImage.Format_Grayscale8)
    un = gris.scaled(1, 1, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    if un.pixelColor(0, 0).value() < 128:
        gris.invertPixels()
    facteur = min(3.0, 5000 / max(1, gris.width()), 5000 / max(1, gris.height()))
    if facteur > 1:
        gris = gris.scaled(round(gris.width() * facteur), round(gris.height() * facteur), Qt.KeepAspectRatio, Qt.SmoothTransformation)
    cadre = QImage(gris.width() + 40, gris.height() + 40, QImage.Format_Grayscale8)     # collé au bord, un mot est mal lu
    cadre.fill(gris.pixelColor(0, 0))
    peintre = QPainter(cadre)
    peintre.drawImage(20, 20, gris)
    peintre.end()
    cadre.setDotsPerMeterX(11811)       # 300 points par pouce
    cadre.setDotsPerMeterY(11811)
    return cadre


def en_png(image):
    tampon = QBuffer()
    tampon.open(QIODevice.WriteOnly)
    image.save(tampon, "PNG")
    return bytes(tampon.data())


def style(sombre):
    fond, encre, survol = (("#1E1F29", "#F2F4FA", "rgba(255,255,255,0.09)") if sombre else
                                 ("#F9FAFE", "#0F172A", "rgba(15,23,42,0.07)"))
    plein, sur_plein = ("#4CC2FF", "#0B1220") if sombre else (theme.BLUE, "#FFFFFF")
    return f"""
QFrame#panneau {{ background: {fond}; border-radius: 22px; }}
QFrame#panneau QLabel {{ color: {encre}; background: transparent; }}
QLabel#lu {{ font-size: 11pt; font-weight: 600; }}
QPushButton#choix {{ color: {encre}; background: transparent; border: 2px solid transparent; border-radius: 14px; padding: 8px 12px;
                     text-align: left; font-size: 10.5pt; outline: none; }}
QPushButton#choix:hover {{ background: {survol}; }}
QPushButton#choix:focus {{ border-color: {plein}; }}
QPushButton#choix[plein="true"] {{ background: {plein}; color: {sur_plein}; font-weight: 600; }}
QPushButton#choix[plein="true"]:focus {{ border-color: {encre}; }}
QPushButton#quitter {{ background: rgba(15,18,30,0.86); color: #FFFFFF; border: none; border-radius: 22px; font-size: 14pt; outline: none; }}
QPushButton#quitter:hover {{ background: #C42B1C; }}
""", encre, sur_plein


class Fenetre(QWidget):
    def __init__(self, photo, dossier, sombre=False, lire=None):
        super().__init__()
        self.setObjectName("entourer")
        self.setWindowTitle("Entourer à l'écran")
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
        self.setCursor(QCursor(Qt.CrossCursor))
        self.setFocusPolicy(Qt.StrongFocus)
        self.photo, self.dossier = photo, dossier
        self.trace, self.zone = [], None
        self.image, self.texte = None, ""
        self.processus = None
        self.fini = False
        self.lire = lire or self.lancer_lecture
        feuille, self.encre, self.sur_plein = style(sombre)
        self.setStyleSheet(feuille)
        self.quitter = QPushButton("✕", self)
        self.quitter.setObjectName("quitter")
        self.quitter.setAccessibleName("Fermer")
        self.quitter.setCursor(QCursor(Qt.ArrowCursor))
        self.quitter.setFocusPolicy(Qt.NoFocus)
        self.quitter.setFixedSize(44, 44)
        self.quitter.clicked.connect(self.close)
        self.panneau = QFrame(self)
        self.panneau.setObjectName("panneau")
        self.panneau.setCursor(QCursor(Qt.ArrowCursor))
        self.panneau.setFixedWidth(LARGEUR_PANNEAU)
        ombre = QGraphicsDropShadowEffect(self.panneau, blurRadius=44, xOffset=0, yOffset=12, color=QColor(0, 0, 0, 120))
        self.panneau.setGraphicsEffect(ombre)
        self.colonne = QVBoxLayout(self.panneau)
        self.colonne.setContentsMargins(14, 14, 14, 14)
        self.colonne.setSpacing(3)
        self.panneau.hide()

    # --- de la fenêtre à la photo --------------------------------------------------------------------------------

    def source(self):
        """La part de la photo que montre cette fenêtre : son écran, parmi tous ceux qui ont été photographiés."""
        ecran, tout = self.screen().geometry(), self.screen().virtualGeometry()
        kx, ky = self.photo.width() / max(1, tout.width()), self.photo.height() / max(1, tout.height())
        return QRectF((ecran.x() - tout.x()) * kx, (ecran.y() - tout.y()) * ky, ecran.width() * kx, ecran.height() * ky)

    def decouper(self, zone):
        source = self.source()
        kx, ky = source.width() / max(1, self.width()), source.height() / max(1, self.height())
        return self.photo.copy(QRectF(source.x() + zone.x() * kx, source.y() + zone.y() * ky, zone.width() * kx, zone.height() * ky).toAlignedRect())

    # --- le dessin -----------------------------------------------------------------------------------------------

    def paintEvent(self, _):
        peintre = QPainter(self)
        peintre.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        peintre.drawImage(QRectF(self.rect()), self.photo, self.source())
        voile = QPainterPath()
        voile.addRect(QRectF(self.rect()))
        if self.zone is not None:
            trou = QPainterPath()
            trou.addRoundedRect(self.zone, 16, 16)
            voile = voile.subtracted(trou)
        peintre.fillPath(voile, QColor(8, 10, 22, 130 if self.zone is not None else 60))
        if self.zone is not None:
            self._lueur(peintre, trou)
        elif len(self.trace) > 1:
            chemin = QPainterPath(self.trace[0])
            for point, suivant in zip(self.trace[1:], self.trace[2:] + self.trace[-1:]):
                chemin.quadTo(point, (point + suivant) / 2)
            self._lueur(peintre, chemin)
        peintre.end()

    def _lueur(self, peintre, chemin):
        peintre.setBrush(Qt.NoBrush)
        for epaisseur, opacite in ((16, 34), (9, 80), (4, 255)):
            couleur = QColor(AUBE)
            couleur.setAlpha(opacite)
            peintre.setPen(QPen(couleur, epaisseur, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            peintre.drawPath(chemin)

    def resizeEvent(self, evenement):
        super().resizeEvent(evenement)
        self.quitter.move(self.width() - self.quitter.width() - 24, 24)
        if self.zone is not None:
            self.placer()

    # --- entourer ------------------------------------------------------------------------------------------------

    def mousePressEvent(self, evenement):
        if evenement.button() != Qt.LeftButton or self.fini:
            return
        self.recommencer()
        self.trace = [evenement.position()]

    def mouseMoveEvent(self, evenement):
        if self.trace and self.zone is None and evenement.buttons() & Qt.LeftButton:
            if (evenement.position() - self.trace[-1]).manhattanLength() >= 3:
                self.trace.append(evenement.position())
                self.update()

    def mouseReleaseEvent(self, evenement):
        if evenement.button() != Qt.LeftButton or not self.trace or self.zone is not None:
            return
        xs, ys = [p.x() for p in self.trace], [p.y() for p in self.trace]
        cadre = QRectF(QPointF(min(xs), min(ys)), QPointF(max(xs), max(ys)))
        self.trace = []
        if max(cadre.width(), cadre.height()) < PETIT:
            self.update()
            return
        self.choisir(cadre.adjusted(-MARGE, -MARGE, MARGE, MARGE))

    def recommencer(self):
        self.arreter_lecture()
        self.trace, self.zone, self.image, self.texte = [], None, None, ""
        self.panneau.hide()
        self.quitter.show()
        self.setFocus()
        self.update()

    def choisir(self, zone):
        self.zone = zone.intersected(QRectF(self.rect()))
        self.image = self.decouper(self.zone)
        self.quitter.hide()
        self.montrer("Je lis…", [])
        self.update()
        self.lire(self.image)

    # --- lire ----------------------------------------------------------------------------------------------------

    def lancer_lecture(self, image):
        fichier = os.path.join(self.dossier, "zone.png")
        pour_la_lecture(image).save(fichier, "PNG")
        processus = QProcess(self)
        env = QProcessEnvironment.systemEnvironment()
        env.insert("OMP_THREAD_LIMIT", "2")
        processus.setProcessEnvironment(env)
        processus.finished.connect(lambda *_: self.lu(bytes(processus.readAllStandardOutput()).decode("utf-8", "replace"))
                                   if self.processus is processus else None)
        processus.errorOccurred.connect(lambda *_: self.lu("") if self.processus is processus else None)
        self.processus = processus
        argv = entourer.commande_lecture(fichier)
        processus.start(argv[0], argv[1:])
        QTimer.singleShot(20000, processus, processus.kill)

    def arreter_lecture(self):
        processus, self.processus = self.processus, None
        if processus is not None and processus.state() != QProcess.NotRunning:
            processus.kill()
            processus.waitForFinished(500)

    def lu(self, tsv):
        self.processus = None
        if self.zone is None or self.fini:
            return
        self.texte = entourer.texte_lu(tsv)
        choix = []
        if self.texte:
            choix.append(("type", "Copier le texte", self.copier_texte))
            for genre, valeur, montre in entourer.trouvailles(self.texte):
                if genre == "site":
                    choix.append(("globe", f"Ouvrir {montre}", lambda v=valeur, m=montre: self.partir(launch.open_url(v), f"J'ouvre {m}.")))
                else:
                    choix.append(("mail", f"Écrire à {montre}", lambda v=valeur: self.partir(launch._start(["xdg-open", "mailto:" + v]), "J'ouvre votre messagerie.")))
        choix += [("image", "Copier l'image", self.copier_image), ("save", "Enregistrer l'image", self.enregistrer)]
        recherche = entourer.commande_recherche(self.texte)
        if recherche:
            choix.append(("search", "Chercher sur Internet", lambda: self.partir(launch._start(recherche), "Firefox cherche ce texte.")))
        self.montrer("" if self.texte else "Pas de texte ici", choix)

    # --- proposer ------------------------------------------------------------------------------------------------

    def montrer(self, titre, choix):
        """Les boutons, sans phrase d'explication ; un titre seulement quand il apprend quelque chose."""
        while self.colonne.count():
            ancien = self.colonne.takeAt(0).widget()
            if ancien is not None:
                ancien.hide()
                ancien.setParent(None)
                ancien.deleteLater()
        if titre:
            haut = QLabel(titre)
            haut.setObjectName("lu")
            haut.setTextFormat(Qt.PlainText)
            haut.setWordWrap(True)
            self.colonne.addWidget(haut)
        self.choix = []
        for i, (icone, nom, action) in enumerate(choix):
            if i == 0 and titre:
                self.colonne.addSpacing(10)
            bouton = QPushButton()
            bouton.setObjectName("choix")
            bouton.ensurePolished()
            bouton.setText(bouton.fontMetrics().elidedText(nom, Qt.ElideMiddle, LARGEUR_PANNEAU - 90).replace("&", "&&"))
            bouton.setProperty("plein", i == 0)
            bouton.setIcon(QIcon(widgets.glyphe(icone, self.sur_plein if i == 0 else self.encre, 18)))
            bouton.setCursor(Qt.PointingHandCursor)
            bouton.setAccessibleName(nom)
            bouton.setToolTip(nom.replace("&", "&amp;").replace("<", "&lt;"))
            bouton.setAutoDefault(True)
            bouton.clicked.connect(lambda _=False, a=action: a() if not self.fini else None)
            self.colonne.addWidget(bouton)
            self.choix.append(bouton)
        self.panneau.show()
        for enfant in self.panneau.findChildren(QWidget, options=Qt.FindDirectChildrenOnly):
            enfant.show()       # ajoutés à un panneau déjà affiché, ils ne compteraient pas encore dans sa hauteur
        self.placer()
        self.panneau.raise_()
        if self.choix:
            self.choix[0].setFocus()

    def placer(self):
        """À droite de la zone, sinon à gauche, sinon par-dessus : toujours entier à l'écran."""
        self.colonne.invalidate()
        self.colonne.activate()
        # sans texte sur plusieurs lignes, Qt ne calcule pas de hauteur pour une largeur (-1)
        hauteur = max(self.colonne.totalHeightForWidth(LARGEUR_PANNEAU), self.colonne.totalMinimumSize().height())
        self.panneau.setFixedHeight(hauteur)
        z, l, bord = self.zone, LARGEUR_PANNEAU, 16
        if z.right() + bord + l <= self.width() - bord:
            x = z.right() + bord
        elif z.left() - bord - l >= bord:
            x = z.left() - bord - l
        else:
            x = self.width() - l - 2 * bord
        y = max(bord, min(self.height() - hauteur - bord, z.center().y() - hauteur / 2))
        self.panneau.move(round(max(bord, x)), round(y))

    # --- agir ----------------------------------------------------------------------------------------------------

    def copier_texte(self):
        self.partir(self.dans_le_presse_papiers(self.texte), "Texte copié")

    def copier_image(self):
        self.partir(self.dans_le_presse_papiers(self.image), "Image copiée")

    def dans_le_presse_papiers(self, quoi):
        return entourer.copier(quoi) if isinstance(quoi, str) else entourer.copier(en_png(quoi), "image/png")

    def enregistrer(self):
        try:
            chemin = entourer.nouveau_fichier()
        except OSError:
            chemin = ""
        self.partir(bool(chemin) and self.image.save(chemin, "PNG"), "Enregistrée dans Images")

    def partir(self, reussi, message):
        """Dit ce qui a été fait, puis s'efface. En cas d'échec, la zone reste là : on peut choisir autre chose."""
        if not reussi:
            self.montrer("Cela n'a pas marché. Essayez autre chose.", [("rotate", "Entourer à nouveau", self.recommencer)])
            return
        self.fini = True
        self.montrer(message, [])
        QTimer.singleShot(MERCI_MS, self.close)

    # --- clavier -------------------------------------------------------------------------------------------------

    def keyPressEvent(self, evenement):
        touche = evenement.key()
        if touche == Qt.Key_Escape:
            if self.zone is not None and not self.fini:
                self.recommencer()
            else:
                self.close()
        elif touche in (Qt.Key_Return, Qt.Key_Enter) and self.zone is None and not self.fini:
            self.choisir(QRectF(self.rect()))
        elif touche in (Qt.Key_Down, Qt.Key_Up) and self.zone is not None:
            self.focusNextPrevChild(touche == Qt.Key_Down)
        else:
            super().keyPressEvent(evenement)

    def closeEvent(self, evenement):
        self.arreter_lecture()
        super().closeEvent(evenement)


def photographier(dossier, attente=8.0):
    """La photo de tous les écrans ; None si elle n'a pas pu être prise."""
    fichier = os.path.join(dossier, "ecran.png")
    try:
        subprocess.run(entourer.commande_photo(fichier), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=attente, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    fin = time.monotonic() + 3
    while True:
        photo = QImage(fichier)
        if not photo.isNull():
            os.unlink(fichier)
            return photo
        if time.monotonic() > fin:
            return None
        time.sleep(0.05)


def lire_fichier(chemin):
    """Le texte d'un fichier image (--lire), sans fenêtre ; None s'il ne s'ouvre pas."""
    image = QImage(chemin)
    if image.isNull():
        return None
    with tempfile.TemporaryDirectory() as dossier:
        fichier = os.path.join(dossier, "zone.png")
        pour_la_lecture(image).save(fichier, "PNG")
        return entourer.texte_lu(launch.run(entourer.commande_lecture(fichier), timeout=60)[1])


def parse(argv):
    parser = argparse.ArgumentParser(prog="binixx-entourer", description="Entourer quelque chose à l'écran pour en copier le texte ou l'image.")
    parser.add_argument("--lire", metavar="IMAGE", help="affiche le texte d'une image, sans fenêtre")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse(sys.argv[1:] if argv is None else argv)
    if args.lire:
        app = QGuiApplication.instance() or QGuiApplication(["binixx-entourer", "-platform", "offscreen"])
        texte = lire_fichier(args.lire)
        print("Cette image ne s'ouvre pas." if texte is None else texte)
        return 1 if texte is None else 0
    app = QApplication(sys.argv[:1])
    app.setApplicationName("binixx-entourer")
    app.setDesktopFileName("binixx-entourer")
    verrou = QLockFile(os.path.join(os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir(), "binixx-entourer.lock"))
    verrou.setStaleLockTime(0)
    if not verrou.tryLock(0):       # déjà ouverte : une deuxième photographierait la première
        return 0
    with tempfile.TemporaryDirectory(prefix="binixx-entourer-", dir=os.environ.get("XDG_RUNTIME_DIR")) as dossier:
        photo = photographier(dossier)
        if photo is None:
            QMessageBox.warning(None, "Entourer à l'écran", "L'écran n'a pas pu être photographié. Réessayez dans un instant.")
            return 1
        fenetre = Fenetre(photo, dossier, theme.est_sombre(app.palette()))
        fenetre.showFullScreen()
        fenetre.activateWindow()
        return app.exec()
