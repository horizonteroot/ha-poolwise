"""Actions (services) of PoolWise."""

from __future__ import annotations

from datetime import datetime

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .boost import END_ACTION, START_ACTION
from .calibration import MODE_CALIBRATE, MODES
from .care import FILTER_ANSWERS, MANUAL_ALKALINITY_INCREASER, MANUAL_PH_INCREASER
from .cleaning import MODE_VACUUM, MODES as CLEANING_MODES
from .const import (
    ATTR_AMOUNT,
    ATTR_ANSWER,
    ATTR_AT,
    ATTR_CALCIUM_HARDNESS,
    ATTR_CONFIG_ENTRY_ID,
    ATTR_CONFIRM,
    ATTR_CONSUMED,
    ATTR_CYANURIC_ACID,
    ATTR_DAYS,
    ATTR_DOUBTFUL,
    ATTR_DURATION,
    ATTR_DURATION_MIN,
    ATTR_END,
    ATTR_FLOOR_CLEAN,
    ATTR_FREE_CHLORINE,
    ATTR_HALF,
    ATTR_HAPPENED,
    ATTR_HEALTH,
    ATTR_HOURS,
    ATTR_IMPORT_HISTORY,
    ATTR_INCLUDE_MANUAL,
    ATTR_KIND,
    ATTR_LOT,
    ATTR_MANUFACTURED,
    ATTR_MEDIA,
    ATTR_MODE,
    ATTR_MODEL,
    ATTR_MODELS,
    ATTR_NOTES,
    ATTR_NOW,
    ATTR_ORP,
    ATTR_PH,
    ATTR_POINTS,
    ATTR_POSITION,
    ATTR_POSITIONS,
    ATTR_PROBE,
    ATTR_PROBE_TYPE,
    ATTR_PRODUCT,
    ATTR_REASON,
    ATTR_RELEARN,
    ATTR_REMAINING,
    ATTR_SOURCE,
    ATTR_START,
    ATTR_TDS,
    ATTR_TIME,
    ATTR_TOTAL_ALKALINITY,
    ATTR_UNCONFIRMED,
    ATTR_UNIT,
    ATTR_USE_SUGGESTED,
    ATTR_VALUE,
    ATTR_VOLUME,
    ATTR_WASTED,
    DOMAIN,
    LEARNED_MODELS,
    PROBES,
    PRODUCTS,
    SERVICE_ADJUST_BOTTLE,
    SERVICE_ANALYZE_KIT_PHOTO,
    SERVICE_ANSWER_FILTER_QUESTION,
    SERVICE_BOOST,
    SERVICE_CALIBRATE_PROBE,
    SERVICE_CALIBRATION_CANCEL,
    SERVICE_CALIBRATION_NEXT,
    SERVICE_CALIBRATION_WAIT,
    SERVICE_CANCEL_BOOST,
    SERVICE_CANCEL_PRIME,
    SERVICE_CLEANING_NEXT,
    SERVICE_DISCARD_DOSES,
    SERVICE_DOSE,
    SERVICE_FILTER_CLEANED,
    SERVICE_LOG_CALIBRATION,
    SERVICE_LOG_MANUAL_DOSE,
    SERVICE_LOG_WATER_TEST,
    SERVICE_NEW_BOTTLE,
    SERVICE_NEW_PROBE,
    SERVICE_PRIME,
    SERVICE_REASSESS_PROBE,
    SERVICE_REFERENCE_READING,
    SERVICE_REPORT_MUD_RAIN,
    SERVICE_RESET_LEARNING,
    SERVICE_RESUME_AUTO,
    SERVICE_SET_FILTRATION_HOURS,
    SERVICE_SET_FLOW_OFFSET,
    SERVICE_SET_PROBE_INFO,
    SERVICE_SET_SUCTION,
    SERVICE_SHOCK,
    SERVICE_START_CLEANING,
    SERVICE_STOP_CLEANING,
    SERVICE_TABLETS_REMOVED,
    SETTING_BOOST_DURATION,
    UNCONFIRMED_KEEP,
    UNCONFIRMED_REFUND,
)
from .coordinator import PoolWiseCoordinator
from .kit_photo import async_fetch_image
from .lifecycle import CHECK_KIT, CHECK_PHOTO
from .model.auto_hours import DURATIONS
from .model.calibration import HEALTH_FAIR, HEALTH_GOOD, HEALTH_WORN
from .model.filter_power import SUCTION_POSITIONS
from .model.flow_offset import MODES as FLOW_OFFSET_MODES
from .model.manual_products import MANUAL_PRODUCTS
from .model.probes import CALIBRATION_KINDS, CALIBRATION_MANUAL, PROBE_TYPES
from .model.products import AMOUNT_ML, AMOUNT_UNITS

ENTRY_SCHEMA = {vol.Optional(ATTR_CONFIG_ENTRY_ID): cv.string}

FILTRATION_HOURS_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Required(ATTR_HOURS): vol.All(vol.Coerce(float), vol.Range(min=0, max=24)),
        vol.Optional(ATTR_DURATION): vol.In(DURATIONS),
        vol.Optional(ATTR_DAYS): vol.All(vol.Coerce(float), vol.Range(min=1, max=60)),
    }
)

BOOST_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Optional(ATTR_DURATION): vol.All(
            vol.Coerce(float), vol.Range(min=0.1, max=24)
        ),
    }
)
CANCEL_BOOST_SCHEMA = vol.Schema(ENTRY_SCHEMA)
# When it was cleaned, if not now: what the pump ran since counts.
FILTER_CLEANED_SCHEMA = vol.Schema({**ENTRY_SCHEMA, vol.Optional(ATTR_AT): cv.datetime})
ANSWER_FILTER_QUESTION_SCHEMA = vol.Schema(
    {**ENTRY_SCHEMA, vol.Required(ATTR_ANSWER): vol.In(FILTER_ANSWERS)}
)
START_CLEANING_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Optional(ATTR_MODE, default=MODE_VACUUM): vol.In(CLEANING_MODES),
    }
)
SET_SUCTION_SCHEMA = vol.Schema(
    {**ENTRY_SCHEMA, vol.Required(ATTR_POSITION): vol.In(SUCTION_POSITIONS)}
)
STOP_CLEANING_SCHEMA = vol.Schema(
    {**ENTRY_SCHEMA, vol.Optional(ATTR_FLOOR_CLEAN, default=False): cv.boolean}
)
REPORT_MUD_RAIN_SCHEMA = vol.Schema(
    {**ENTRY_SCHEMA, vol.Optional(ATTR_HAPPENED, default=True): cv.boolean}
)
NEW_BOTTLE_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Required(ATTR_PRODUCT): vol.In(PRODUCTS),
        vol.Optional(ATTR_CONSUMED, default=0): vol.All(
            vol.Coerce(float), vol.Range(min=0)
        ),
        vol.Optional(ATTR_UNIT, default=AMOUNT_ML): vol.In(AMOUNT_UNITS),
        vol.Optional(ATTR_MANUFACTURED): cv.date,
    }
)


DOSE_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Required(ATTR_PRODUCT): vol.In(PRODUCTS),
        vol.Optional(ATTR_VOLUME): vol.All(vol.Coerce(float), vol.Range(min=1)),
        vol.Optional(ATTR_USE_SUGGESTED, default=False): cv.boolean,
        vol.Optional(ATTR_HALF, default=True): cv.boolean,
        vol.Optional(ATTR_DURATION_MIN): vol.All(
            vol.Coerce(float), vol.Range(min=1, max=240)
        ),
    }
)
LOG_MANUAL_DOSE_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Required(ATTR_PRODUCT): vol.In(
            [
                *PRODUCTS,
                *MANUAL_PRODUCTS,
                MANUAL_PH_INCREASER,
                MANUAL_ALKALINITY_INCREASER,
            ]
        ),
        # mL of acid or liquid chlorine poured in.
        vol.Optional(ATTR_VOLUME): vol.All(
            vol.Coerce(float), vol.Range(min=1, max=100000)
        ),
        # Tablets put in the floater, or grams of granules.
        vol.Optional(ATTR_AMOUNT): vol.All(
            vol.Coerce(float), vol.Range(min=0.5, max=100000)
        ),
        vol.Optional(ATTR_TIME): cv.datetime,
    }
)
WATER_TEST_KEYS = (
    ATTR_FREE_CHLORINE,
    ATTR_TOTAL_ALKALINITY,
    ATTR_CALCIUM_HARDNESS,
    ATTR_CYANURIC_ACID,
    ATTR_TDS,
    # Last: the pH is also a check of the probe, and may be refused.
    ATTR_PH,
)
WATER_TEST_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Optional(ATTR_PH): vol.All(vol.Coerce(float), vol.Range(min=0, max=14)),
        vol.Optional(ATTR_FREE_CHLORINE): vol.All(
            vol.Coerce(float), vol.Range(min=0, max=50)
        ),
        vol.Optional(ATTR_TOTAL_ALKALINITY): vol.All(
            vol.Coerce(float), vol.Range(min=0, max=500)
        ),
        vol.Optional(ATTR_CALCIUM_HARDNESS): vol.All(
            vol.Coerce(float), vol.Range(min=0, max=1500)
        ),
        vol.Optional(ATTR_CYANURIC_ACID): vol.All(
            vol.Coerce(float), vol.Range(min=0, max=300)
        ),
        vol.Optional(ATTR_TDS): vol.All(vol.Coerce(float), vol.Range(min=0, max=10000)),
        # Where the values come from: the kit read by eye, or a photo of it.
        vol.Optional(ATTR_SOURCE, default=CHECK_KIT): vol.In([CHECK_KIT, CHECK_PHOTO]),
        # The photo was not a good one and its values are logged all the
        # same: every value (true), or only those named.
        vol.Optional(ATTR_DOUBTFUL, default=False): vol.Any(
            cv.boolean, vol.All(cv.ensure_list, [vol.In(WATER_TEST_KEYS)])
        ),
    }
)
KIT_PHOTO_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Exclusive(ATTR_ENTITY_ID, "image"): cv.entity_domain(["image", "camera"]),
        vol.Exclusive(ATTR_MEDIA, "image"): cv.string,
        vol.Optional(ATTR_POSITIONS): dict,
    }
)
SHOCK_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Optional(ATTR_CONFIRM, default=False): cv.boolean,
        vol.Optional(ATTR_NOW, default=False): cv.boolean,
    }
)
ADJUST_BOTTLE_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Required(ATTR_PRODUCT): vol.In(PRODUCTS),
        vol.Optional(ATTR_UNIT, default=AMOUNT_ML): vol.In(AMOUNT_UNITS),
        vol.Optional(ATTR_UNCONFIRMED): vol.In([UNCONFIRMED_REFUND, UNCONFIRMED_KEEP]),
        vol.Exclusive(ATTR_CONSUMED, "amount"): vol.All(
            vol.Coerce(float), vol.Range(min=0)
        ),
        vol.Exclusive(ATTR_REMAINING, "amount"): vol.All(
            vol.Coerce(float), vol.Range(min=0)
        ),
        # Product that left the bottle and never reached the pool.
        vol.Optional(ATTR_WASTED): vol.All(vol.Coerce(float), vol.Range(min=0)),
    }
)
PRIME_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Required(ATTR_PRODUCT): vol.In(PRODUCTS),
        vol.Optional(ATTR_VOLUME): vol.All(
            vol.Coerce(float), vol.Range(min=5, max=500)
        ),
        # The outlet of the pump is out of the injector, in a container.
        vol.Optional(ATTR_CONFIRM, default=False): cv.boolean,
    }
)


REFERENCE_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Optional(ATTR_PH): vol.All(vol.Coerce(float), vol.Range(min=0, max=14)),
        vol.Optional(ATTR_ORP): vol.All(
            vol.Coerce(float), vol.Range(min=-500, max=1500)
        ),
        vol.Optional(ATTR_FREE_CHLORINE): vol.All(
            vol.Coerce(float), vol.Range(min=0, max=50)
        ),
        vol.Optional(ATTR_TOTAL_ALKALINITY): vol.All(
            vol.Coerce(float), vol.Range(min=0, max=500)
        ),
        vol.Optional(ATTR_CYANURIC_ACID): vol.All(
            vol.Coerce(float), vol.Range(min=0, max=300)
        ),
    }
)
RESET_LEARNING_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Optional(ATTR_IMPORT_HISTORY, default=False): cv.boolean,
        vol.Optional(ATTR_MODELS, default=list): vol.All(
            cv.ensure_list, [vol.In(LEARNED_MODELS)]
        ),
    }
)
DISCARD_DOSES_SCHEMA = vol.Schema(
    {
        **ENTRY_SCHEMA,
        vol.Required(ATTR_PRODUCT): vol.In(PRODUCTS),
        vol.Optional(ATTR_START): cv.datetime,
        vol.Optional(ATTR_END): cv.datetime,
        # The doses poured by hand and logged did reach the water.
        vol.Optional(ATTR_INCLUDE_MANUAL, default=False): cv.boolean,
    }
)
PROBE_SCHEMA = vol.Schema({**ENTRY_SCHEMA, vol.Required(ATTR_PROBE): vol.In(PROBES)})
REASSESS_SCHEMA = PROBE_SCHEMA.extend(
    {
        vol.Optional(ATTR_HEALTH): vol.In([HEALTH_GOOD, HEALTH_FAIR, HEALTH_WORN]),
        vol.Optional(ATTR_REASON): vol.All(cv.string, vol.Length(max=200)),
    }
)
PROBE_INFO_SCHEMA = PROBE_SCHEMA.extend(
    {
        vol.Optional(ATTR_MODEL): vol.All(cv.string, vol.Length(max=60)),
        vol.Optional(ATTR_LOT): vol.All(cv.string, vol.Length(max=60)),
        vol.Optional(ATTR_MANUFACTURED): cv.date,
        vol.Optional(ATTR_NOTES): vol.All(cv.string, vol.Length(max=500)),
    }
)
FLOW_OFFSET_SCHEMA = PROBE_SCHEMA.extend(
    {
        vol.Optional(ATTR_MODE): vol.In(FLOW_OFFSET_MODES),
        vol.Optional(ATTR_VALUE): vol.All(vol.Coerce(float), vol.Range(-200, 200)),
        vol.Optional(ATTR_RELEARN, default=False): cv.boolean,
    }
)
NEW_PROBE_SCHEMA = PROBE_SCHEMA.extend(
    {
        vol.Optional(ATTR_PROBE_TYPE): vol.In(PROBE_TYPES),
        vol.Optional(ATTR_MODEL): vol.All(cv.string, vol.Length(max=60)),
    }
)
CALIBRATE_SCHEMA = PROBE_SCHEMA.extend(
    {
        vol.Optional(ATTR_MODE, default=MODE_CALIBRATE): vol.In(MODES),
        vol.Optional(ATTR_POINTS): vol.All(
            cv.ensure_list, [vol.All(vol.Coerce(float), vol.Range(min=0, max=1000))]
        ),
    }
)
LOG_CALIBRATION_SCHEMA = PROBE_SCHEMA.extend(
    {vol.Optional(ATTR_KIND, default=CALIBRATION_MANUAL): vol.In(CALIBRATION_KINDS)}
)


@callback
def async_get_coordinator(
    hass: HomeAssistant, call: ServiceCall
) -> PoolWiseCoordinator:
    """Return the coordinator a call is for: the given entry, or the only one."""
    entries = [
        entry
        for entry in hass.config_entries.async_entries(DOMAIN)
        if entry.state is ConfigEntryState.LOADED
    ]
    entry_id = call.data.get(ATTR_CONFIG_ENTRY_ID)
    if entry_id:
        for entry in entries:
            if entry.entry_id == entry_id:
                return entry.runtime_data
        raise ServiceValidationError(
            translation_domain=DOMAIN,
            translation_key="entry_not_found",
            translation_placeholders={"entry_id": entry_id},
        )
    if len(entries) == 1:
        return entries[0].runtime_data
    raise ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key="entry_not_loaded" if not entries else "entry_required",
    )


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions."""

    async def _boost(call: ServiceCall) -> None:
        coordinator = async_get_coordinator(hass, call)
        hours = call.data.get(ATTR_DURATION) or float(
            coordinator.live[SETTING_BOOST_DURATION]
        )
        await coordinator.boost.async_start(float(hours), START_ACTION)

    async def _cancel_boost(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).boost.async_finish(END_ACTION)

    async def _new_bottle(call: ServiceCall) -> None:
        coordinator = async_get_coordinator(hass, call)
        product = call.data[ATTR_PRODUCT]
        manufactured = call.data.get(ATTR_MANUFACTURED)
        if manufactured is not None and manufactured > dt_util.now().date():
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="time_in_future"
            )
        await coordinator.async_new_bottle(
            product,
            coordinator.amount_ml(
                product, float(call.data[ATTR_CONSUMED]), call.data[ATTR_UNIT]
            ),
            manufactured,
        )

    async def _dose(call: ServiceCall) -> None:
        volume = call.data.get(ATTR_VOLUME)
        await async_get_coordinator(hass, call).dosing.async_manual_dose(
            call.data[ATTR_PRODUCT],
            None if volume is None else float(volume),
            use_suggested=bool(call.data[ATTR_USE_SUGGESTED]),
            half=bool(call.data[ATTR_HALF]),
            duration_min=call.data.get(ATTR_DURATION_MIN),
        )

    async def _log_manual_dose(call: ServiceCall) -> None:
        at = call.data.get(ATTR_TIME)
        if at is not None:
            if at.tzinfo is None:
                at = at.replace(tzinfo=dt_util.DEFAULT_TIME_ZONE)
            at = dt_util.as_utc(at)
            if at > dt_util.utcnow():
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="time_in_future"
                )
        product = call.data[ATTR_PRODUCT]
        key = (
            ATTR_AMOUNT
            if product
            in (*MANUAL_PRODUCTS, MANUAL_PH_INCREASER, MANUAL_ALKALINITY_INCREASER)
            else ATTR_VOLUME
        )
        amount = call.data.get(key)
        if amount is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="manual_amount_required",
                translation_placeholders={"field": key},
            )
        await async_get_coordinator(hass, call).async_log_manual_dose(
            product, float(amount), at
        )

    async def _log_water_test(call: ServiceCall) -> ServiceResponse:
        readings = {
            key: float(call.data[key])
            for key in WATER_TEST_KEYS
            if call.data.get(key) is not None
        }
        if not readings:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="reference_empty"
            )
        coordinator = async_get_coordinator(hass, call)
        source = call.data[ATTR_SOURCE]
        doubtful = call.data[ATTR_DOUBTFUL] if source == CHECK_PHOTO else False
        result = await coordinator.async_reference(readings, source, doubtful)
        if source == CHECK_PHOTO:
            # The photo that was read has done its job.
            coordinator.kit_photo.async_finish()
        return result if call.return_response else None

    async def _analyze_kit_photo(call: ServiceCall) -> ServiceResponse:
        coordinator = async_get_coordinator(hass, call)
        entity_id, media = call.data.get(ATTR_ENTITY_ID), call.data.get(ATTR_MEDIA)
        if entity_id is None and media is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="kit_photo_no_image"
            )
        manager = coordinator.kit_photo
        photo = await manager.async_add(await async_fetch_image(hass, entity_id, media))
        try:
            result = await manager.async_analyze(
                photo.photo_id, call.data.get(ATTR_POSITIONS)
            )
        finally:
            # Nobody is left to confirm it: the photo is done with.
            manager.async_finish(photo.photo_id)
        return result if call.return_response else None

    async def _shock(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).care.async_shock(
            confirm=bool(call.data[ATTR_CONFIRM]),
            at_once=bool(call.data[ATTR_NOW]),
            cause="action",
        )

    async def _tablets_removed(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).care.async_tablets_removed()

    async def _filter_cleaned(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).care.async_filter_cleaned(
            call.data.get(ATTR_AT)
        )

    async def _answer_filter_question(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).care.async_answer_filter_question(
            call.data[ATTR_ANSWER]
        )

    async def _set_filtration_hours(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).async_set_filtration_hours(
            call.data[ATTR_HOURS],
            call.data.get(ATTR_DURATION),
            call.data.get(ATTR_DAYS),
        )

    async def _resume_auto(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).async_resume_auto()

    async def _adjust_bottle(call: ServiceCall) -> None:
        consumed = call.data.get(ATTR_CONSUMED)
        remaining = call.data.get(ATTR_REMAINING)
        unconfirmed = call.data.get(ATTR_UNCONFIRMED)
        wasted = call.data.get(ATTR_WASTED)
        if (
            consumed is None
            and remaining is None
            and unconfirmed is None
            and wasted is None
        ):
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="adjust_empty"
            )
        coordinator = async_get_coordinator(hass, call)
        product, unit = call.data[ATTR_PRODUCT], call.data[ATTR_UNIT]
        await coordinator.async_adjust_bottle(
            product,
            consumed_ml=(
                None
                if consumed is None
                else coordinator.amount_ml(product, float(consumed), unit)
            ),
            remaining_ml=(
                None
                if remaining is None
                else coordinator.amount_ml(product, float(remaining), unit)
            ),
            refund_unconfirmed=(
                None if unconfirmed is None else unconfirmed == UNCONFIRMED_REFUND
            ),
            wasted_ml=(
                None
                if wasted is None
                else coordinator.amount_ml(product, float(wasted), unit)
            ),
        )

    async def _reference(call: ServiceCall) -> None:
        readings = {
            key: float(call.data[key])
            for key in (
                ATTR_PH,
                ATTR_ORP,
                ATTR_FREE_CHLORINE,
                ATTR_TOTAL_ALKALINITY,
                ATTR_CYANURIC_ACID,
            )
            if call.data.get(key) is not None
        }
        if not readings:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="reference_empty"
            )
        await async_get_coordinator(hass, call).async_reference(readings)

    async def _log_calibration(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).async_log_calibration(
            call.data[ATTR_PROBE], call.data[ATTR_KIND]
        )

    async def _reset_learning(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).async_reset_learning(
            bool(call.data[ATTR_IMPORT_HISTORY]), list(call.data[ATTR_MODELS])
        )

    def _moment(call: ServiceCall, key: str) -> datetime | None:
        at = call.data.get(key)
        if at is None:
            return None
        if at.tzinfo is None:
            at = at.replace(tzinfo=dt_util.DEFAULT_TIME_ZONE)
        return dt_util.as_utc(at)

    async def _discard_doses(call: ServiceCall) -> ServiceResponse:
        start, end = _moment(call, ATTR_START), _moment(call, ATTR_END)
        if start is not None and start > dt_util.utcnow():
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="time_in_future"
            )
        if start is not None and end is not None and end < start:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="period_reversed"
            )
        result = await async_get_coordinator(hass, call).async_discard_doses(
            call.data[ATTR_PRODUCT], start, end, bool(call.data[ATTR_INCLUDE_MANUAL])
        )
        return result if call.return_response else None

    async def _reassess_probe(call: ServiceCall) -> ServiceResponse:
        result = await async_get_coordinator(hass, call).async_reassess_probe(
            call.data[ATTR_PROBE],
            call.data.get(ATTR_HEALTH),
            call.data.get(ATTR_REASON),
        )
        return result if call.return_response else None

    async def _set_probe_info(call: ServiceCall) -> ServiceResponse:
        info = {
            key: (
                call.data[key].isoformat()
                if key == ATTR_MANUFACTURED
                else str(call.data[key]).strip()
            )
            for key in (ATTR_MODEL, ATTR_LOT, ATTR_MANUFACTURED, ATTR_NOTES)
            if key in call.data
        }
        if not info:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="probe_info_empty"
            )
        manufactured = call.data.get(ATTR_MANUFACTURED)
        if manufactured is not None and manufactured > dt_util.now().date():
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="time_in_future"
            )
        result = await async_get_coordinator(hass, call).async_set_probe_info(
            call.data[ATTR_PROBE], info
        )
        return result if call.return_response else None

    async def _set_flow_offset(call: ServiceCall) -> ServiceResponse:
        result = await async_get_coordinator(hass, call).async_set_flow_offset(
            call.data[ATTR_PROBE],
            call.data.get(ATTR_MODE),
            call.data.get(ATTR_VALUE),
            call.data[ATTR_RELEARN],
        )
        return result if call.return_response else None

    async def _prime(call: ServiceCall) -> ServiceResponse:
        result = await async_get_coordinator(hass, call).dosing.async_prime(
            call.data[ATTR_PRODUCT],
            call.data.get(ATTR_VOLUME),
            bool(call.data[ATTR_CONFIRM]),
        )
        return result if call.return_response else None

    async def _cancel_prime(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).dosing.async_cancel_prime()

    async def _calibration_wait(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).calibration.async_wait()

    async def _new_probe(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).async_new_probe(
            call.data[ATTR_PROBE],
            call.data.get(ATTR_PROBE_TYPE),
            call.data.get(ATTR_MODEL),
        )

    async def _calibrate(call: ServiceCall) -> None:
        points = call.data.get(ATTR_POINTS)
        await async_get_coordinator(hass, call).calibration.async_start(
            call.data[ATTR_PROBE],
            list(points) if points else None,
            call.data[ATTR_MODE],
        )

    async def _calibration_next(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).calibration.async_next()

    async def _calibration_cancel(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).calibration.async_cancel()

    async def _start_cleaning(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).cleaning.async_start(
            call.data[ATTR_MODE]
        )

    async def _set_suction(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).suction.async_set_position(
            call.data[ATTR_POSITION]
        )

    async def _cleaning_next(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).cleaning.async_next()

    async def _stop_cleaning(call: ServiceCall) -> None:
        cleaning = async_get_coordinator(hass, call).cleaning
        if call.data[ATTR_FLOOR_CLEAN]:
            await cleaning.async_floor_clean()
        else:
            await cleaning.async_stop()

    async def _report_mud_rain(call: ServiceCall) -> None:
        await async_get_coordinator(hass, call).episodes.async_report_mud(
            call.data[ATTR_HAPPENED]
        )

    hass.services.async_register(
        DOMAIN, SERVICE_REFERENCE_READING, _reference, REFERENCE_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_LOG_CALIBRATION, _log_calibration, LOG_CALIBRATION_SCHEMA
    )
    # These two save into the options of the entry and load it again: only
    # an administrator may call them. A call with no user (an automation)
    # still goes through.
    async_register_admin_service(
        hass, DOMAIN, SERVICE_NEW_PROBE, _new_probe, NEW_PROBE_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_CALIBRATE_PROBE, _calibrate, CALIBRATE_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_CALIBRATION_NEXT, _calibration_next, CANCEL_BOOST_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_CALIBRATION_WAIT, _calibration_wait, CANCEL_BOOST_SCHEMA
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_REASSESS_PROBE,
        _reassess_probe,
        REASSESS_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_PROBE_INFO,
        _set_probe_info,
        PROBE_INFO_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    async_register_admin_service(
        hass,
        DOMAIN,
        SERVICE_SET_FLOW_OFFSET,
        _set_flow_offset,
        FLOW_OFFSET_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_PRIME,
        _prime,
        PRIME_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_CANCEL_PRIME, _cancel_prime, CANCEL_BOOST_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_START_CLEANING, _start_cleaning, START_CLEANING_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_CLEANING_NEXT, _cleaning_next, CANCEL_BOOST_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SET_SUCTION, _set_suction, SET_SUCTION_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_STOP_CLEANING, _stop_cleaning, STOP_CLEANING_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_REPORT_MUD_RAIN, _report_mud_rain, REPORT_MUD_RAIN_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_CALIBRATION_CANCEL, _calibration_cancel, CANCEL_BOOST_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_RESET_LEARNING, _reset_learning, RESET_LEARNING_SCHEMA
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_DISCARD_DOSES,
        _discard_doses,
        DISCARD_DOSES_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(DOMAIN, SERVICE_DOSE, _dose, DOSE_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_LOG_MANUAL_DOSE, _log_manual_dose, LOG_MANUAL_DOSE_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_ADJUST_BOTTLE, _adjust_bottle, ADJUST_BOTTLE_SCHEMA
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_LOG_WATER_TEST,
        _log_water_test,
        WATER_TEST_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_ANALYZE_KIT_PHOTO,
        _analyze_kit_photo,
        KIT_PHOTO_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(DOMAIN, SERVICE_SHOCK, _shock, SHOCK_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_TABLETS_REMOVED, _tablets_removed, CANCEL_BOOST_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_FILTER_CLEANED, _filter_cleaned, FILTER_CLEANED_SCHEMA
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_ANSWER_FILTER_QUESTION,
        _answer_filter_question,
        ANSWER_FILTER_QUESTION_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_FILTRATION_HOURS,
        _set_filtration_hours,
        FILTRATION_HOURS_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_RESUME_AUTO, _resume_auto, CANCEL_BOOST_SCHEMA
    )
    hass.services.async_register(DOMAIN, SERVICE_BOOST, _boost, BOOST_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_CANCEL_BOOST, _cancel_boost, CANCEL_BOOST_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_NEW_BOTTLE, _new_bottle, NEW_BOTTLE_SCHEMA
    )
