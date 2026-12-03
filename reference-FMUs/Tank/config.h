#ifndef config_h
#define config_h

#include <stdbool.h>

// define class name and unique id
#define MODEL_IDENTIFIER Tank
#define INSTANTIATION_TOKEN "{5E2D7C41-9A3F-4B68-A1D0-3C7F5E9B2A64}"

#define MODEL_EXCHANGE

#define MAX_CONTINUOUS_STATES 1

#define SET_FLOAT64

// the nominal of the state h depends on parameters
#define GET_NOMINALS_OF_CONTINUOUS_STATES

#define FIXED_SOLVER_STEP 1e-2
#define DEFAULT_STOP_TIME 20

// number of outlets
#define N_OUT 2

typedef enum {
    vr_time, vr_h, vr_der_h, vr_q_in, vr_q_out,
    vr_A, vr_c, vr_h_b, vr_h_t, vr_h_range, vr_q_out_max, vr_q_out_nominal
} ValueReference;

typedef struct {
    double h;
    double h_start;     // guess for h set by the importer in Instantiated
    bool   h_start_set; // whether the importer set h_start
    double der_h;
    double q_in;
    double q_out[N_OUT];
    double A;
    double c[N_OUT];
    double h_b;
    double h_t;
    double h_range;
    double q_out_max[N_OUT];
} ModelData;

#endif /* config_h */
