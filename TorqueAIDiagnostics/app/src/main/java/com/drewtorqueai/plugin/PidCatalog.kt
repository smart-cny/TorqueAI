package com.drewtorqueai.plugin

object PidCatalog {
    val STANDARD = linkedMapOf(
        "rpm" to "010C", "speed" to "010D", "coolant_temp" to "0105",
        "intake_air_temp" to "010F", "engine_load" to "0104", "maf" to "0110",
        "throttle_position" to "0111", "short_term_fuel_trim_b1" to "0106",
        "long_term_fuel_trim_b1" to "0107", "short_term_fuel_trim_b2" to "0108",
        "long_term_fuel_trim_b2" to "0109", "o2_b1s1_voltage" to "0114",
        "intake_manifold_pressure" to "010B", "timing_advance" to "010E"
    )
    val ENHANCED_NAME_HINTS = listOf("Misfire", "Knock Retard", "Oil Pressure", "Fuel Pressure", "Cylinder")
}
