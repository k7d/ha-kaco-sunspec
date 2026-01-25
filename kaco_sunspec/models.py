"""SunSpec model definitions and constants."""

# SunSpec base address (Modbus address 40001 = register 0 in 1-based addressing)
# pymodbus uses 0-based addressing, so 40001 becomes 40000
SUNSPEC_BASE_ADDRESS = 40000

# "SunS" identifier in big-endian
SUNSPEC_IDENTIFIER = 0x53756E53

# Model IDs
MODEL_COMMON = 1
MODEL_INVERTER_SINGLE_PHASE = 101
MODEL_INVERTER_SPLIT_PHASE = 102
MODEL_INVERTER_3PHASE = 103
MODEL_MPPT = 160
MODEL_END = 0xFFFF

# SunSpec inverter operating states (Model 103)
INVERTER_STATES = {
    1: "Off",
    2: "Sleeping",
    3: "Starting",
    4: "MPPT",
    5: "Throttled",
    6: "Shutting Down",
    7: "Fault",
    8: "Standby",
}

# Model 103 register offsets (from model base address + 2 for header)
# After model ID (1 reg) and length (1 reg), data starts
MODEL_103_OFFSETS = {
    "A": 0,        # Total AC current (uint16)
    "AphA": 1,     # Phase A current (uint16)
    "AphB": 2,     # Phase B current (uint16)
    "AphC": 3,     # Phase C current (uint16)
    "A_SF": 4,     # Current scale factor (int16)
    "PPVphAB": 5,  # Line-to-line voltage AB (uint16)
    "PPVphBC": 6,  # Line-to-line voltage BC (uint16)
    "PPVphCA": 7,  # Line-to-line voltage CA (uint16)
    "PhVphA": 8,   # Phase A voltage (uint16)
    "PhVphB": 9,   # Phase B voltage (uint16)
    "PhVphC": 10,  # Phase C voltage (uint16)
    "V_SF": 11,    # Voltage scale factor (int16)
    "W": 12,       # AC power (int16)
    "W_SF": 13,    # AC power scale factor (int16)
    "Hz": 14,      # Frequency (uint16)
    "Hz_SF": 15,   # Frequency scale factor (int16)
    "VA": 16,      # Apparent power (int16)
    "VA_SF": 17,   # Apparent power scale factor (int16)
    "VAr": 18,     # Reactive power (int16)
    "VAr_SF": 19,  # Reactive power scale factor (int16)
    "PF": 20,      # Power factor (int16)
    "PF_SF": 21,   # Power factor scale factor (int16)
    "WH": 22,      # Lifetime energy - high word (uint32)
    "WH_SF": 24,   # Energy scale factor (int16)
    "DCA": 25,     # DC current (uint16)
    "DCA_SF": 26,  # DC current scale factor (int16)
    "DCV": 27,     # DC voltage (uint16)
    "DCV_SF": 28,  # DC voltage scale factor (int16)
    "DCW": 29,     # DC power (int16)
    "DCW_SF": 30,  # DC power scale factor (int16)
    "TmpCab": 31,  # Cabinet temperature (int16)
    "TmpSnk": 32,  # Heat sink temperature (int16)
    "TmpTrns": 33, # Transformer temperature (int16)
    "TmpOt": 34,   # Other temperature (int16)
    "Tmp_SF": 35,  # Temperature scale factor (int16)
    "St": 36,      # Operating state (uint16)
    "StVnd": 37,   # Vendor-specific state (uint16)
    "Evt1": 38,    # Event flags 1 (uint32)
    "Evt2": 40,    # Event flags 2 (uint32)
    "EvtVnd1": 42, # Vendor event 1 (uint32)
    "EvtVnd2": 44, # Vendor event 2 (uint32)
    "EvtVnd3": 46, # Vendor event 3 (uint32)
    "EvtVnd4": 48, # Vendor event 4 (uint32)
}

# Model 160 (MPPT) register offsets
MODEL_160_OFFSETS = {
    "DCA_SF": 0,   # DC current scale factor
    "DCV_SF": 1,   # DC voltage scale factor
    "DCW_SF": 2,   # DC power scale factor
    "DCWH_SF": 3,  # DC energy scale factor
    "Evt": 4,      # Global events (uint32)
    "N": 6,        # Number of modules
    "TmsPer": 7,   # Timestamp period
    # Module data starts at offset 8, each module is 20 registers
}

# Per-module offsets within Model 160 (20 registers per module)
MODEL_160_MODULE_SIZE = 20
MODEL_160_MODULE_OFFSETS = {
    "ID": 0,       # Module ID (uint16)
    "IDStr": 1,    # Module ID string (8 chars = 4 regs)
    "DCA": 5,      # DC current (uint16)
    "DCV": 6,      # DC voltage (uint16)
    "DCW": 7,      # DC power (uint16)
    "DCWH": 8,     # DC lifetime energy (uint32)
    "Tms": 10,     # Timestamp (uint32)
    "Tmp": 12,     # Temperature (int16)
    "DCSt": 13,    # Operating state (uint16)
    "DCEvt": 14,   # Module events (uint32)
}

# Model 1 (Common) register offsets
MODEL_1_OFFSETS = {
    "Mn": 0,       # Manufacturer (16 chars = 8 regs)
    "Md": 16,      # Model (16 chars = 8 regs)
    "Opt": 32,     # Options (8 chars = 4 regs)
    "Vr": 40,      # Version (8 chars = 4 regs)
    "SN": 48,      # Serial number (16 chars = 8 regs)
    "DA": 64,      # Modbus device address (uint16)
}
MODEL_1_LENGTH = 65  # Fixed length for model 1
