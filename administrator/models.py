import uuid
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def generate_kode_reservasi():
    tanggal = timezone.localdate().strftime("%Y%m%d")
    kode_acak = uuid.uuid4().hex[:6].upper()

    return f"RSV-{tanggal}-{kode_acak}"


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMINISTRATOR = "administrator", "Administrator"
        RESEPSIONIS = "resepsionis", "Resepsionis"
        CUSTOMER = "customer", "Customer"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.CUSTOMER,
    )

    nomor_hp = models.CharField(
        max_length=20,
        blank=True,
    )

    alamat = models.TextField(
        blank=True,
    )

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = self.Role.ADMINISTRATOR

        super().save(*args, **kwargs)

    def __str__(self):
        return self.get_full_name() or self.username


class Fasilitas(models.Model):
    nama = models.CharField(
        max_length=100,
        unique=True,
    )

    deskripsi = models.TextField(
        blank=True,
    )

    aktif = models.BooleanField(
        default=True,
    )

    class Meta:
        ordering = ["nama"]
        verbose_name_plural = "Fasilitas"

    def __str__(self):
        return self.nama


class TipeKamar(models.Model):
    nama = models.CharField(
        max_length=100,
        unique=True,
    )

    deskripsi = models.TextField()

    kapasitas = models.PositiveIntegerField(
        default=2,
    )

    fasilitas = models.ManyToManyField(
        Fasilitas,
        blank=True,
        related_name="tipe_kamar",
    )

    class Meta:
        ordering = ["nama"]
        verbose_name_plural = "Tipe kamar"

    def __str__(self):
        return self.nama


class Kamar(models.Model):
    class Status(models.TextChoices):
        TERSEDIA = "tersedia", "Tersedia"
        TERISI = "terisi", "Terisi"
        PERAWATAN = "perawatan", "Perawatan"
        NONAKTIF = "nonaktif", "Nonaktif"

    nomor_kamar = models.CharField(
        max_length=20,
        unique=True,
    )

    nama_kamar = models.CharField(
        max_length=100,
    )

    tipe_kamar = models.ForeignKey(
        TipeKamar,
        on_delete=models.PROTECT,
        related_name="daftar_kamar",
    )

    lantai = models.PositiveIntegerField(
        default=1,
    )

    harga_per_malam = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.TERSEDIA,
    )

    foto = models.ImageField(
        upload_to="kamar/",
        blank=True,
        null=True,
    )

    deskripsi = models.TextField(
        blank=True,
    )

    aktif = models.BooleanField(
        default=True,
    )

    dibuat_pada = models.DateTimeField(
        auto_now_add=True,
    )

    diperbarui_pada = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["nomor_kamar"]
        verbose_name_plural = "Kamar"

    def __str__(self):
        return f"{self.nomor_kamar} - {self.nama_kamar}"


class Reservasi(models.Model):
    class Status(models.TextChoices):
        MENUNGGU_PEMBAYARAN = (
            "menunggu_pembayaran",
            "Menunggu Pembayaran",
        )

        MENUNGGU_VERIFIKASI = (
            "menunggu_verifikasi",
            "Menunggu Verifikasi",
        )

        DIKONFIRMASI = "dikonfirmasi", "Dikonfirmasi"
        CHECK_IN = "check_in", "Check In"
        CHECK_OUT = "check_out", "Check Out"
        SELESAI = "selesai", "Selesai"
        DIBATALKAN = "dibatalkan", "Dibatalkan"

    class Sumber(models.TextChoices):
        ONLINE = "online", "Online"
        DATANG_LANGSUNG = "datang_langsung", "Datang Langsung"

    kode_reservasi = models.CharField(
        max_length=30,
        unique=True,
        default=generate_kode_reservasi,
        editable=False,
    )

    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reservasi_customer",
    )

    kamar = models.ForeignKey(
        Kamar,
        on_delete=models.PROTECT,
        related_name="daftar_reservasi",
    )

    dibuat_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="reservasi_dibuat",
    )

    tanggal_check_in = models.DateField()

    tanggal_check_out = models.DateField()

    jumlah_tamu = models.PositiveIntegerField(
        default=1,
    )

    catatan = models.TextField(
        blank=True,
    )

    harga_per_malam = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )

    total_harga = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        editable=False,
    )

    sumber = models.CharField(
        max_length=20,
        choices=Sumber.choices,
        default=Sumber.ONLINE,
    )

    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.MENUNGGU_PEMBAYARAN,
    )

    dibuat_pada = models.DateTimeField(
        auto_now_add=True,
    )

    diperbarui_pada = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["-dibuat_pada"]
        verbose_name_plural = "Reservasi"

    @property
    def jumlah_malam(self):
        if not self.tanggal_check_in or not self.tanggal_check_out:
            return 0

        selisih = self.tanggal_check_out - self.tanggal_check_in

        return max(selisih.days, 0)

    def clean(self):
        super().clean()

        if (
            self.tanggal_check_in
            and self.tanggal_check_out
            and self.tanggal_check_out <= self.tanggal_check_in
        ):
            raise ValidationError(
                {
                    "tanggal_check_out":
                    "Tanggal check-out harus setelah tanggal check-in."
                }
            )

        if self.customer_id:
            if self.customer.role != User.Role.CUSTOMER:
                raise ValidationError(
                    {
                        "customer":
                        "Pengguna yang dipilih harus memiliki role Customer."
                    }
                )

        if self.kamar_id and self.jumlah_tamu:
            kapasitas = self.kamar.tipe_kamar.kapasitas

            if self.jumlah_tamu > kapasitas:
                raise ValidationError(
                    {
                        "jumlah_tamu":
                        f"Kapasitas maksimal kamar adalah {kapasitas} tamu."
                    }
                )

        if (
            self.kamar_id
            and self.tanggal_check_in
            and self.tanggal_check_out
            and self.status != self.Status.DIBATALKAN
        ):
            reservasi_bentrok = Reservasi.objects.filter(
                kamar=self.kamar,
                tanggal_check_in__lt=self.tanggal_check_out,
                tanggal_check_out__gt=self.tanggal_check_in,
            ).exclude(
                status=self.Status.DIBATALKAN,
            )

            if self.pk:
                reservasi_bentrok = reservasi_bentrok.exclude(
                    pk=self.pk,
                )

            if reservasi_bentrok.exists():
                raise ValidationError(
                    "Kamar sudah dipesan pada tanggal tersebut."
                )

    def save(self, *args, **kwargs):
        if self.kamar_id and not self.harga_per_malam:
            self.harga_per_malam = self.kamar.harga_per_malam

        self.total_harga = (
            Decimal(self.jumlah_malam)
            * Decimal(self.harga_per_malam or 0)
        )

        self.full_clean()

        super().save(*args, **kwargs)

    def __str__(self):
        return self.kode_reservasi


class Pembayaran(models.Model):
    class Metode(models.TextChoices):
        TRANSFER = "transfer", "Transfer Bank"
        TUNAI = "tunai", "Tunai"

    class Status(models.TextChoices):
        MENUNGGU = "menunggu", "Menunggu Verifikasi"
        DIVERIFIKASI = "diverifikasi", "Diverifikasi"
        DITOLAK = "ditolak", "Ditolak"

    reservasi = models.OneToOneField(
        Reservasi,
        on_delete=models.CASCADE,
        related_name="pembayaran",
    )

    metode = models.CharField(
        max_length=20,
        choices=Metode.choices,
        default=Metode.TRANSFER,
    )

    jumlah_bayar = models.DecimalField(
        max_digits=12,
        decimal_places=2,
    )

    bukti_pembayaran = models.ImageField(
        upload_to="pembayaran/",
        blank=True,
        null=True,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.MENUNGGU,
    )

    diverifikasi_oleh = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="pembayaran_diverifikasi",
    )

    tanggal_verifikasi = models.DateTimeField(
        blank=True,
        null=True,
    )

    catatan_verifikasi = models.TextField(
        blank=True,
    )

    dibuat_pada = models.DateTimeField(
        auto_now_add=True,
    )

    diperbarui_pada = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        ordering = ["-dibuat_pada"]
        verbose_name_plural = "Pembayaran"

    def __str__(self):
        return f"Pembayaran {self.reservasi.kode_reservasi}"


class InformasiHotel(models.Model):
    nama_hotel = models.CharField(
        max_length=150,
        default="Rose Haven Hotel",
    )

    alamat = models.TextField()

    nomor_telepon = models.CharField(
        max_length=30,
    )

    email = models.EmailField()

    deskripsi = models.TextField(
        blank=True,
    )

    nama_bank = models.CharField(
        max_length=100,
        blank=True,
    )

    nomor_rekening = models.CharField(
        max_length=50,
        blank=True,
    )

    nama_pemilik_rekening = models.CharField(
        max_length=100,
        blank=True,
    )

    diperbarui_pada = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        verbose_name_plural = "Informasi hotel"

    def __str__(self):
        return self.nama_hotel