# Machine-generated prototype translations need review by a native speaker before real use.
import re


LANGUAGES = {
    "en": "English",
    "es": "Español",
}

# The languages passengers can pick. Spanish keeps its translations below but is not offered
# until a native speaker has reviewed them; set PASSENGER_LANGUAGES = ("en", "es") in the app
# config to offer it (the tests do).
DEFAULT_OFFERED = ("en",)

TRANSLATIONS = {
    "en": {
        "prototype": "Prototype · synthetic data only",
        "signed_in": "Signed in as {name} ({role})",
        "passenger": "passenger",
        "logout": "Log out",
        "dev_sign_in": "Dev sign-in is ON: anyone can sign in as any role.",
        "switch_role": "Switch role",
        "language": "Language",
        "change_language": "Change language",
        "invalid_language": "Choose one of the available languages.",
        "inbox": "Passenger inbox",
        "no_notices": "You have no flight notifications.",
        "view_alternatives": "View alternative flights for booking {booking_id}",
        "alternatives": "Alternative flights",
        "alternatives_for": "Alternative flights for booking {booking_id}",
        "flight": "Flight",
        "departure": "Departure (UTC)",
        "available_seats": "Available seats",
        "action": "Action",
        "rebook": "Rebook",
        "no_alternatives": "No alternative flights are available for this booking.",
        "back_to_inbox": "Back to inbox",
        "confirmed": "Rebooking confirmed",
        "confirmation": "Booking {booking_id} was rebooked onto {flight_number}.",
        "reference": "(reference {number})",
        "delay": "Your flight {flight} has been delayed.",
        "delay_minutes": "Your flight {flight} has been delayed by {minutes} minutes.",
        "rebooking_failed": "Rebooking unsuccessful",
        "request_used": "This request has already been used. Reload your alternatives.",
        "booking_changed": "Your booking changed. Reload your alternatives.",
        "flight_unavailable": "This flight is no longer an available alternative.",
        "reservation_outage": "Reservation system unavailable. Your original booking is unchanged.",
        "reservation_declined": "The reservation system declined this request.",
        "seats_changed": "Seat availability changed. Please refresh your alternatives.",
        "bad_request": "Something in that request wasn't valid",
        "check_form": "Check the form and try again.",
        "expired_form": "This form has expired",
        "reload_page": "Reload the page and try again.",
        "not_found": "Page not found",
        "page_unavailable": "That page doesn't exist, or you don't have access to it.",
        "unexpected_error": "Something went wrong",
        "try_again": "Please try again. If it keeps happening, tell the team.",
    },
    "es": {
        "prototype": "Prototipo · solo datos ficticios",
        "signed_in": "Sesión iniciada como {name} ({role})",
        "passenger": "pasajero",
        "logout": "Cerrar sesión",
        "dev_sign_in": "El acceso de desarrollo está activo: cualquiera puede entrar con cualquier rol.",
        "switch_role": "Cambiar rol",
        "language": "Idioma",
        "change_language": "Cambiar idioma",
        "invalid_language": "Elige uno de los idiomas disponibles.",
        "inbox": "Bandeja de entrada del pasajero",
        "no_notices": "No tienes notificaciones de vuelos.",
        "view_alternatives": "Ver vuelos alternativos para la reserva {booking_id}",
        "alternatives": "Vuelos alternativos",
        "alternatives_for": "Vuelos alternativos para la reserva {booking_id}",
        "flight": "Vuelo",
        "departure": "Salida (UTC)",
        "available_seats": "Asientos disponibles",
        "action": "Acción",
        "rebook": "Cambiar vuelo",
        "no_alternatives": "No hay vuelos alternativos para esta reserva.",
        "back_to_inbox": "Volver a la bandeja de entrada",
        "confirmed": "Cambio de vuelo confirmado",
        "confirmation": "La reserva {booking_id} se cambió al vuelo {flight_number}.",
        "reference": "(referencia {number})",
        "delay": "Tu vuelo {flight} se ha retrasado.",
        "delay_minutes": "Tu vuelo {flight} se ha retrasado {minutes} minutos.",
        "rebooking_failed": "No se pudo cambiar el vuelo",
        "request_used": "Esta solicitud ya se usó. Vuelve a cargar los vuelos alternativos.",
        "booking_changed": "Tu reserva cambió. Vuelve a cargar los vuelos alternativos.",
        "flight_unavailable": "Este vuelo ya no está disponible como alternativa.",
        "reservation_outage": "El sistema de reservas no está disponible. Tu reserva original sigue igual.",
        "reservation_declined": "El sistema de reservas rechazó esta solicitud.",
        "seats_changed": "Cambió la disponibilidad de asientos. Actualiza los vuelos alternativos.",
        "bad_request": "La solicitud no es válida",
        "check_form": "Revisa el formulario e inténtalo de nuevo.",
        "expired_form": "Este formulario ha caducado",
        "reload_page": "Vuelve a cargar la página e inténtalo de nuevo.",
        "not_found": "No se encontró la página",
        "page_unavailable": "La página no existe o no tienes acceso.",
        "unexpected_error": "Algo salió mal",
        "try_again": "Inténtalo de nuevo. Si el problema continúa, avisa al equipo.",
    },
}

DELAY_NOTICE = re.compile(
    r"Your flight (?:\(reference (?P<reference>[0-9]+)\)|(?P<flight>[^\s()]+))"
    r" has been delayed(?: by (?P<minutes>[0-9]+) minutes)?\."
)


def translate(lang, key, **values):
    english = TRANSLATIONS["en"]
    return TRANSLATIONS.get(lang, english).get(key, english[key]).format(**values)


def translate_notice(lang, message):
    if lang == "en":
        return message
    notice = DELAY_NOTICE.fullmatch(message)
    if notice is None:
        return message

    flight = notice["flight"]
    if notice["reference"] is not None:
        flight = translate(lang, "reference", number=notice["reference"])
    if notice["minutes"] is None:
        return translate(lang, "delay", flight=flight)
    return translate(lang, "delay_minutes", flight=flight, minutes=notice["minutes"])
