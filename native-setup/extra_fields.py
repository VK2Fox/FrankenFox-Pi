# FF_SETUP51 -- options supported by the native MMDVMHost and DMRGateway.
add("DMR RF","MMDVM-Host","DMR",[t("WhiteList","Allowed DMR radio IDs (blank = unrestricted)","","idlist")])
add("DMR master","DMRGateway","DMR Network 1",[t("Options","DMR master options (e.g. StartRef=1910;RelinkTime=15)","","dmroptions"),t("Id","Master login ID incl. ESSID (0 = base radio ID)","0","masterid")])
add("DMRGateway information","DMRGateway","Info",[t("URL","Node website / QRZ URL","","url")])
