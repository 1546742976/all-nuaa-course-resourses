#include <stdio.h>

int main()
{
	printf("ÇëÊäÈë¿¼ºËµÈ¼¶£¨A~E£©£º\n");
	char X;
	scanf("%c",&X);
	if(X=='A' || X=='A'+32) {
		printf("90~100");
	}
	if(X=='B' || X=='B'+32){
		printf("80~89");
	}
	if(X=='C' || X=='C'+32){
		printf("70~79");
	}
	if(X=='D' || X=='D'+32){
		printf("60~69");
	}
	if(X=='E' || X=='E'+32){
		printf("0~59");
	}
	if((X>69 && X<91) || (X>101 && X<123)){
		printf("error");
	}
	return 0; 
}
